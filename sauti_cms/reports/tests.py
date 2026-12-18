import base64
from datetime import timedelta
from unittest.mock import Mock, patch

import requests

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from users.models import Role
from . import notifications, openchs, openchs_cases
from .models import Report

User = get_user_model()


def run_inline(func, *args):
    """Stand-in for run_after_commit: no thread, so tests can see the result."""
    func(*args)


def make_user(username, role, **extra):
    return User.objects.create_user(
        username, extra.pop('email', f'{username}@example.org'), 'pass-12345',
        role=Role.objects.get(slug=role), **extra,
    )


@override_settings(OPENCHS_API_URL='')
class ReportTests(APITestCase):
    def setUp(self):
        self.editor = make_user('editor', 'editor')
        self.other = make_user('other', 'editor', first_name='Other', last_name='Person')
        self.viewer = make_user('viewer', 'viewer')
        self.report = Report.objects.create(
            category='GBV', description='Details', contact_name='Jane Doe', location='',
        )
        patcher = patch('reports.views.run_after_commit', side_effect=run_inline)
        patcher.start()
        self.addCleanup(patcher.stop)

    def patch_report(self, **data):
        return self.client.patch(f'/api/reports/{self.report.pk}/', data, format='json')

    def submit(self):
        return self.client.post('/api/reports/', {
            'intake_category': 'GBV', 'description': 'Help', 'reporting_for': 'SELF',
            'reporter': {'phone': '0700000000', 'safe_to_contact': True},
        }, format='json')

    def test_new_report_emails_everyone_who_manages_reports(self):
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(sorted(mail.outbox[0].bcc), ['editor@example.org', 'other@example.org'])

    def test_mail_failure_does_not_lose_the_report(self):
        with patch('reports.notifications.EmailMessage.send', side_effect=OSError('down')):
            self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(Report.objects.count(), 2)

    def test_inactive_and_blank_addresses_are_skipped(self):
        User.objects.filter(pk=self.other.pk).update(is_active=False)
        User.objects.filter(pk=self.editor.pk).update(email='')
        self.assertEqual(notifications.emails_with_permission('manage_reports'), [])

    def test_escalating_assigns_notes_and_notifies_the_assignee_only(self):
        self.client.force_authenticate(self.editor)
        response = self.patch_report(
            status='ESCALATED', assigned_to=self.other.pk, status_note='Needs a senior officer',
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.report.refresh_from_db()
        self.assertIsNotNone(self.report.escalated_at)
        self.assertEqual(self.report.assigned_to, self.other)
        self.assertEqual(self.report.followups.get().action_taken, 'Needs a senior officer')
        self.assertEqual(mail.outbox[0].bcc, ['other@example.org'])

    def test_escalating_without_assignee_notifies_all_case_managers(self):
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.patch_report(status='ESCALATED').status_code, 200)
        self.assertEqual(len(mail.outbox[0].bcc), 2)

    def test_saving_again_without_a_status_change_does_not_notify(self):
        self.client.force_authenticate(self.editor)
        self.patch_report(status='ESCALATED')
        self.patch_report(status='ESCALATED', location='Kampala')
        self.assertEqual(len(mail.outbox), 1)

    def test_cannot_assign_to_someone_who_cannot_manage_reports(self):
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.patch_report(assigned_to=self.viewer.pk).status_code, 400)

    def test_resolved_date_is_set_kept_and_cleared(self):
        self.client.force_authenticate(self.editor)
        self.patch_report(status='RESOLVED')
        self.report.refresh_from_db()
        self.assertIsNotNone(self.report.resolved_at)
        self.patch_report(status='CLOSED')
        self.report.refresh_from_db()
        self.assertIsNotNone(self.report.resolved_at)
        self.patch_report(status='IN_PROGRESS')
        self.report.refresh_from_db()
        self.assertIsNone(self.report.resolved_at)

    def test_openchs_case_id_can_be_recorded(self):
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.patch_report(openchs_case_id='OC-42').status_code, 200)
        detail = self.client.get(f'/api/reports/{self.report.pk}/').data
        self.assertEqual(detail['openchs_case_id'], 'OC-42')
        self.assertFalse(detail['openchs_connected'])

    def test_list_has_what_the_search_needs(self):
        self.client.force_authenticate(self.editor)
        row = self.client.get('/api/reports/list/').data[0]
        self.assertEqual(row['contact_name'], 'Jane Doe')
        self.assertEqual(row['location'], '')

    def test_assignees_and_dashboard_follow_the_permission(self):
        self.client.force_authenticate(self.editor)
        names = [p['name'] for p in self.client.get('/api/reports/assignees/').data]
        self.assertEqual(names, ['editor', 'Other Person'])
        self.assertEqual(self.client.get('/api/dashboard/stats/').data['reports']['total'], 1)

        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get('/api/reports/assignees/').status_code, 403)
        self.assertEqual(self.client.get('/api/dashboard/stats/').data['reports']['total'], 0)

    def test_follow_up_is_saved_against_the_report_in_the_address(self):
        self.client.force_authenticate(self.editor)
        url = f'/api/reports/{self.report.pk}/followup/'
        self.assertEqual(self.client.post(url, {'action_taken': 'Called back'}).status_code, 201)
        self.assertEqual(self.report.followups.count(), 1)


def answer(status=201, ids=('501',), errors=None):
    body = {'errors': errors} if errors else {'messages': [[i] for i in ids]}
    return Mock(status_code=status, json=Mock(return_value=body))


@override_settings(
    OPENCHS_API_URL='https://helpline.test/helpline/api/', OPENCHS_USERNAME='u',
    OPENCHS_PASSWORD='p', OPENCHS_CHANNEL='WEBSITE',
)
class HelplineTests(APITestCase):
    def setUp(self):
        for target, kwargs in (
            ('reports.views.run_after_commit', {'side_effect': run_inline}),
            ('reports.openchs.requests.request', {'return_value': answer()}),
        ):
            patcher = patch(target, **kwargs)
            self.request = patcher.start()
            self.addCleanup(patcher.stop)

    def submit(self, **extra):
        data = {
            'intake_category': 'CHILD_PROTECTION', 'incident_type': 'NEGLECT',
            'description': 'She said \u201chelp\u201d at the caf\u00e9', 'reporting_for': 'CHILD',
            'location': 'Kampala', 'victim_location': 'Gulu',
            'affected_persons': [{'name': 'Test Child', 'age': '12', 'gender': 'FEMALE'}],
            'reporter': {'name': 'Jane', 'phone': '+256700000000', 'safe_to_contact': True},
            **extra,
        }
        return self.client.post('/api/reports/', data, format='json')

    def sent_text(self):
        return base64.b64decode(self.request.call_args.kwargs['json']['message']).decode()

    def make_due(self):
        Report.objects.update(helpline_last_attempt_at=timezone.now() - timedelta(hours=2))

    def test_new_report_is_saved_and_sent(self):
        reference = self.submit().data['reference_number']
        report = Report.objects.get()
        self.assertEqual((report.helpline_status, report.helpline_message_id), ('SENT', '501'))
        method, url = self.request.call_args.args
        self.assertEqual((method, url), ('POST', 'https://helpline.test/helpline/api/msg/'))
        message = self.request.call_args.kwargs['json']
        self.assertEqual(message['channel'], 'WEBSITE')
        self.assertEqual(message['session_id'], reference)
        self.assertEqual(message['from'], '+256700000000')
        text = self.sent_text()
        for expected in (reference, 'Case Category: Child Protection - Neglect', 'Reporter Name: Jane',
                         'Client Name: Test Child', 'Client Age: 12 years', 'Client Sex: Female',
                         'Current Location: Gulu', 'Incident Location: Kampala',
                         'CASE NARRATIVE\nShe said "help" at the cafe'):
            self.assertIn(expected, text)

    def test_optional_answers_are_saved_and_sent(self):
        person = {'name': 'Jane', 'phone': '+256700000000', 'safe_to_contact': True}
        self.submit(perpetrator_name='Okello John',
                    reporter={**person, 'age': '41', 'gender': 'FEMALE', 'relationship': 'Aunt'})
        report = Report.objects.get()
        self.assertEqual(
            (report.perpetrator_name, report.relationship_to_victim, report.reporter_age, report.reporter_gender),
            ('Okello John', 'Aunt', 41, 'FEMALE'))
        text = self.sent_text()
        for expected in ("Perpetrator's Name: Okello John", 'Reporter Age: 41 years', 'Reporter Sex: Female',
                         "Reporter's Relationship with Client: Aunt"):
            self.assertIn(expected, text)

    def test_skipped_or_odd_optional_answers_never_lose_the_report(self):
        person = {'name': 'Jane', 'phone': '+256700000000', 'safe_to_contact': True}
        for extra in ({}, {'age': None, 'gender': None, 'relationship': None},
                      {'age': 'forty', 'gender': 'X', 'relationship': 'Alien'}, {'age': [1], 'relationship': {'a': 1}},
                      {'age': 999}):
            response = self.submit(perpetrator_name=None, reporter={**person, **extra})
            self.assertEqual(response.status_code, 201, extra)
            report = Report.objects.latest('pk')
            self.assertEqual((report.perpetrator_name, report.relationship_to_victim, report.reporter_age,
                              report.reporter_gender), ('', '', None, ''))
        self.assertIn("Perpetrator's Name: Not given", self.sent_text())

    def test_self_report_names_the_reporter_once_asked(self):
        self.submit(reporting_for='SELF', reporter={'phone': '+256700000000', 'safe_to_contact': True})
        text = self.sent_text()
        self.assertIn('Reporter Name: Test Child', text)
        self.assertIn('Reporter is also a Client: Yes', text)

    def test_other_scripts_are_not_dropped(self):
        self.submit(description='\u0645\u0633\u0627\u0639\u062f\u0629')
        self.assertIn('\u0645\u0633\u0627\u0639\u062f\u0629', self.sent_text())

    def test_certificate_problem_is_named_and_setting_is_used(self):
        self.request.side_effect = requests.exceptions.SSLError('secret details')
        self.assertEqual(self.submit().status_code, 201)
        report = Report.objects.get()
        self.assertEqual(report.helpline_status, 'PENDING')
        self.assertIn('security certificate', report.helpline_error)
        self.assertNotIn('secret', report.helpline_error)
        self.assertIs(self.request.call_args.kwargs['verify'], True)
        with self.settings(OPENCHS_VERIFY_SSL='/certs/helpline.pem'):
            self.make_due()
            openchs.send_due_reports()
        self.assertEqual(self.request.call_args.kwargs['verify'], '/certs/helpline.pem')

    def test_helpline_down_keeps_the_report_and_retries(self):
        self.request.side_effect = requests.ConnectionError('secret details')
        self.assertEqual(self.submit().status_code, 201)
        report = Report.objects.get()
        self.assertEqual(report.helpline_status, 'PENDING')
        self.assertNotIn('secret', report.helpline_error)

        self.assertEqual(openchs.send_due_reports(), (0, 0))  # too soon
        self.make_due()
        self.request.side_effect = [answer(200, ids=()), answer(ids=('777',))]
        self.assertEqual(openchs.send_due_reports(), (1, 1))
        report.refresh_from_db()
        self.assertEqual((report.helpline_status, report.helpline_message_id), ('SENT', '777'))
        self.assertEqual(report.helpline_error, '')

    def test_retry_does_not_send_twice_when_only_the_reply_was_lost(self):
        self.request.side_effect = requests.ReadTimeout()
        self.submit()
        self.make_due()
        self.request.reset_mock()
        self.request.side_effect = [answer(200, ids=('501',))]
        self.assertEqual(openchs.send_due_reports(), (1, 1))
        self.assertEqual([c.args[0] for c in self.request.call_args_list], ['GET'])

    def test_refused_login_is_recorded(self):
        self.request.return_value = answer(412, errors=[['error', 'Invalid Username or Password!']])
        self.submit()
        self.assertIn('Invalid Username or Password', Report.objects.get().helpline_error)

    def test_forwarding_sends_old_reports_once(self):
        report = Report.objects.create(category='GBV', description='Old', contact_phone='0700')
        self.assertEqual(openchs.send_due_reports(), (0, 0))  # old reports are not sent on their own
        self.client.force_authenticate(make_user('editor', 'editor'))
        url = f'/api/reports/{report.pk}/'
        self.client.patch(url, {'status': 'FORWARDED'}, format='json')
        self.client.patch(url, {'status': 'IN_PROGRESS'}, format='json')
        self.client.patch(url, {'status': 'FORWARDED'}, format='json')
        self.assertEqual(self.request.call_count, 1)
        self.assertEqual(self.client.get(url).data['helpline_status'], 'SENT')

    def test_psea_is_stored_as_psea_and_unknown_types_are_refused(self):
        self.submit(intake_category='OTHER')
        self.assertEqual(Report.objects.get().category, 'PSEA')
        self.assertEqual(self.submit(intake_category='NONSENSE').status_code, 400)

    @override_settings(OPENCHS_PASSWORD='')
    def test_nothing_is_sent_until_configured(self):
        self.submit()
        self.assertEqual(Report.objects.get().helpline_status, '')
        self.request.assert_not_called()


class FakeHelpline:
    """Behaves like the helpline's case pages, as seen on the demo system."""
    LISTS = {
        '362557': [('87', '^Abuse'), ('362420', '^Abuse^Child Neglect')],
        '101': [('361954', '^31-45'), ('361951', '^10-13'), ('361958', '^Unknown')],
        '120': [('122', '^Female'), ('361948', '^Unknown')],
        '236634': [('362086', '^Self'), ('236642', '^Aunt'), ('362035', '^Unknown')],
        '88': [
            ('1', '^CENTRAL^KAMPALA'), ('2', '^NORTHERN^GULU'), ('3', '^NORTHERN^AGAGO'),
            ('10', '^CENTRAL^KAMPALA^KCCA'), ('11', '^NORTHERN^AGAGO^AGAGO'),
            ('20', '^CENTRAL^KAMPALA^KCCA^KAWEMPE DIVISION'), ('21', '^CENTRAL^KAMPALA^KCCA^CENTRAL DIVISION'),
            ('22', '^CENTRAL^KAMPALA^KCCA^NAKAWA DIVISION'), ('23', '^CENTRAL^GOMBA^X^KYEGONZA'),
            ('24', '^EASTERN^IGANGA^X^KYEGONZA'),
            ('30', '^CENTRAL^KAMPALA^KCCA^KAWEMPE DIVISION^KYEBANDO'), ('31', '^CENTRAL^KAMPALA^KCCA^NAKAWA DIVISION^BANDA'),
        ],
    }

    def __init__(self):
        self.reporters, self.cases, self.clients, self.perpetrators, self.fail_on = [], [], [], [], None

    @staticmethod
    def reply(name, rows, code=200):
        fields = sorted({f for r in rows for f in r}) or ['id']
        return Mock(status_code=code, json=Mock(return_value={
            name: [[r.get(f, '') for f in fields] for r in rows],
            f'{name}_k': {f: [str(i)] for i, f in enumerate(fields)},
        }))

    def __call__(self, method, url, params=None, json=None, **kwargs):
        path = url.split('/api/')[1]
        if path == self.fail_on:
            raise requests.ReadTimeout('secret details')
        if path == 'subcategories/':
            root = params['root_id']
            return self.reply('subcategories', [
                {'id': i, 'fullname': n, 'root_id': root, 'isactive': '1'} for i, n in self.LISTS[root]
                if params.get('level', n.count('^')) == n.count('^') and params.get('fullname', '').lower() in n.lower()
            ])
        if method == 'GET' and path == 'cases/':
            return self.reply('cases', self.cases)  # ignores the filter on purpose
        if method == 'GET':
            return Mock(status_code=200, json=Mock(return_value={
                key: value for name in ('clients', 'reporters', 'perpetrators')
                for key, value in self.reply(name, getattr(self, name)).json().items()}))
        rows = getattr(self, path.strip('/'))
        rows.append({**json, 'id': str(900 + len(rows))})
        return self.reply(path.strip('/'), rows[-1:], 201)


@override_settings(
    OPENCHS_API_URL='https://helpline.test/helpline/api/', OPENCHS_USERNAME='u',
    OPENCHS_PASSWORD='p', OPENCHS_CHANNEL='WEBSITE',
)
class HelplineCaseTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.helpline = FakeHelpline()
        patcher = patch('reports.openchs_cases.requests.request', side_effect=self.helpline)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.report = Report.objects.create(
            category='CHILD_PROTECTION', incident_type='NEGLECT', description='What happened',
            reporting_for='CHILD', contact_name='Jane', contact_phone='+256 700 000000',
            alternative_contact='jane@example.org', location='Kampala', victim_location='Gulu',
            affected_persons=[{'name': 'Child One', 'age': '12', 'gender': 'FEMALE'}, {'name': '', 'age': ''},
                              {'name': 'Child Two', 'age': '', 'gender': ''}],
        )
        self.url = f'/api/reports/{self.report.pk}/helpline-case/'
        self.client.force_authenticate(make_user('editor', 'editor'))

    def create(self, **extra):
        return self.client.post(
            self.url, {'category_id': '362420', 'priority': '3', 'gbv_related': '0', **extra}, format='json')

    def test_form_suggests_the_matching_category(self):
        data = self.client.get(self.url).data
        self.assertEqual(data['suggested'], {
            'category_id': '362420', 'priority': '2', 'gbv_related': '', 'location_id': '2'})
        self.assertIn({'id': '362420', 'name': 'Abuse > Child Neglect'}, data['categories'])

    def test_case_is_created_with_reporter_and_clients(self):
        self.assertEqual(self.create().status_code, 201)
        reporter, case = self.helpline.reporters[0], self.helpline.cases[0]
        self.assertEqual((reporter['fname'], reporter['phone'], reporter['phone2'], reporter['email']),
                         ('Jane', '256700000000', '', 'jane@example.org'))
        self.assertEqual((case['src'], case['src_uid'], case['case_category_id'], case['priority'], case['status']),
                         ('WEBSITE', self.report.reference_number, '362420', '3', '1'))
        self.assertEqual(case['reporter_id'], '900')
        self.assertTrue(case['plan'])
        self.assertIn('Incident location: Kampala', case['narrative'])
        self.assertEqual(
            [(c['fname'], c['age_group_id'], c['sex_id'], c['landmark'], c['case_id']) for c in self.helpline.clients],
            [('Child One', '361951', '122', 'Gulu', '900'), ('Child Two', '361958', '361948', 'Gulu', '900')])
        self.report.refresh_from_db()
        self.assertEqual((self.report.openchs_case_id, self.report.status), ('900', 'FORWARDED'))
        self.assertIsNotNone(self.report.forwarded_to_openchs_at)
        self.assertIn('900 (Abuse > Child Neglect)', self.report.followups.get().action_taken)

    def test_second_press_does_not_create_a_second_case(self):
        self.create()
        self.assertEqual(self.create().status_code, 409)
        self.assertEqual(len(self.helpline.cases), 1)

    def test_retry_finishes_a_half_created_case(self):
        self.helpline.fail_on = 'clients/'
        response = self.create()
        self.assertEqual(response.status_code, 502)
        self.assertIn('Case 900 was created', response.data['detail'])
        self.assertNotIn('secret', response.data['detail'])
        self.helpline.fail_on = None
        self.assertEqual(self.create().status_code, 200)
        self.assertEqual((len(self.helpline.cases), len(self.helpline.clients)), (1, 2))

    def test_another_reports_case_is_never_linked(self):
        self.helpline.cases.append({'id': '1', 'src_uid': 'CASE-SOMEONE-ELSE'})
        self.assertEqual(self.create().data['case_id'], '901')

    def test_failure_leaves_the_report_unchanged(self):
        self.helpline.fail_on = 'cases/'
        self.assertEqual(self.create().status_code, 502)
        self.report.refresh_from_db()
        self.assertEqual((self.report.openchs_case_id, self.report.status), (None, 'PENDING'))

    def test_bad_choices_closed_reports_and_outsiders_are_refused(self):
        self.assertEqual(self.create(category_id='1').status_code, 400)
        self.assertEqual(self.create(priority='9').status_code, 400)
        Report.objects.update(status='CLOSED')
        self.assertEqual(self.create().status_code, 409)
        self.client.force_authenticate(User.objects.create_user('nobody', 'n@example.org', 'pass-12345'))
        self.assertEqual(self.create().status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.create().status_code, (401, 403))
        self.assertEqual(self.helpline.cases, [])

    def test_alternative_number_with_a_note_and_location_are_mapped(self):
        Report.objects.update(
            alternative_contact='+256700000003 (LC1 chairperson)', victim_location='Kyebando, Kawempe Division, Kampala')
        data = self.client.get(self.url).data
        self.assertEqual(data['suggested']['location_id'], '30')
        self.assertEqual(data['preview']['reporter']['phone2'], '256700000003')
        self.create(location_id='30')
        self.assertEqual(self.helpline.reporters[0]['phone2'], '256700000003')
        self.assertEqual(self.helpline.reporters[0]['location_id'], '')  # the reporter's own place was not asked
        self.assertEqual({c['location_id'] for c in self.helpline.clients}, {'30'})
        self.assertIn('LC1 chairperson', self.helpline.cases[0]['narrative'])

    def test_optional_answers_are_mapped(self):
        Report.objects.update(
            perpetrator_name='Okello John', relationship_to_victim='Aunt', reporter_age=41, reporter_gender='FEMALE')
        preview = self.client.get(self.url).data['preview']
        self.assertEqual(preview['reporter']['age'], '41')
        self.create()
        reporter, clients = self.helpline.reporters[0], self.helpline.clients
        self.assertEqual((reporter['age'], reporter['age_group_id'], reporter['sex_id']), ('41', '361954', '122'))
        self.assertEqual([c.get('relationship_id') for c in clients], ['236642', None])
        self.assertEqual([(p['fname'], p['case_id']) for p in self.helpline.perpetrators], [('Okello John', '900')])

    def test_skipped_answers_add_no_perpetrator_or_relationship(self):
        self.create()
        self.assertEqual(self.helpline.perpetrators, [])
        self.assertNotIn('relationship_id', self.helpline.clients[0])

    def test_retry_adds_only_the_missing_perpetrator(self):
        Report.objects.update(perpetrator_name='Okello John')
        self.helpline.fail_on = 'perpetrators/'
        self.assertEqual(self.create().status_code, 502)
        self.helpline.fail_on = None
        self.assertEqual(self.create().status_code, 200)
        self.assertEqual((len(self.helpline.clients), len(self.helpline.perpetrators)), (2, 1))

    def test_self_report_makes_the_reporter_the_client(self):
        Report.objects.update(
            reporting_for='SELF', contact_name='', alternative_contact='Mark@Example.org',
            affected_persons=[{'name': 'Mark', 'age': '12', 'gender': 'FEMALE'}])
        self.create(location_id='2')
        reporter, client = self.helpline.reporters[0], self.helpline.clients[0]
        for field in ('fname', 'phone', 'email', 'age', 'sex_id', 'location_id', 'landmark'):
            self.assertEqual(reporter[field], client[field])
        self.assertEqual((client['fname'], client['phone'], client['email']), ('Mark', '256700000000', 'mark@example.org'))
        self.assertEqual((client['relationship_id'], client['is_reporter_id']), ('362086', '900'))

    def test_locations_are_matched_but_never_guessed(self):
        for typed, expected in (
            ('Kyebando, Kawempe Division, Kampala', '30'), ('kAMPALA', '1'), ('Kampala, Nakawa', '22'),
            ('Kawempe Central, Kampala', '20'), ('Agago', '3'), ('Nakawa', '22'), ('Gulu town', '2'),
            ('Kampala or Gulu', None), ('Kyegonza', None), ('Kileleshwa', None), ('Central', None), ('', None),
        ):
            found = openchs_cases.find_location(typed)
            self.assertEqual(found and found['id'], expected, typed)
        self.assertEqual(self.create(location_id='999').status_code, 400)

    def test_phone_numbers(self):
        for typed, expected in (('+256700000000', '256700000000'), ('0700 000 000', '256700000000'),
                                ('700000000', '256700000000'), ('+254712345678', '254712345678'),
                                ('00256700000000', '256700000000'), ('+256700000003 (LC1 chairperson)', '256700000003'),
                                ('call 0700 000000 or 0711 111111', '256700000000'), ('0700000000 0711111111', '256700000000'),
                                ('Plot 12, Kampala Road', ''), ('12', ''), ('a@b.org', ''), (None, '')):
            self.assertEqual(openchs_cases.phone_number(typed), expected)
