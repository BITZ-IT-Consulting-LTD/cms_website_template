from unittest.mock import patch

from django.core import mail
from rest_framework.test import APITestCase

from reports.models import Report
from reports.tests import make_user, run_inline
from .models import FeedbackMessage
from .triage import looks_like_help_request


class TriageTests(APITestCase):
    def test_requests_for_help_are_flagged(self):
        for text in (
            'Please help me, my uncle beats me every day',
            'I want to kill myself',
            'i don’t want to live anymore',
            'my parents left me home alone for a week',
            'A girl in our village was defiled',
            'Nnyabo nyamba, bankuba',
            'naomba msaada, baba ananipiga',
            'i am scared to go home',
        ):
            self.assertTrue(looks_like_help_request(text), text)

    def test_ordinary_messages_are_not_flagged(self):
        for text in (
            'Great website, well done to the team.',
            'What are your opening hours at the Kireka office?',
            'We would like to partner with you on a school campaign.',
            'The PDF link on the resources page is broken.',
            '',
        ):
            self.assertFalse(looks_like_help_request(text), text)


class FeedbackTests(APITestCase):
    def setUp(self):
        self.editor = make_user('editor', 'editor')
        self.viewer = make_user('viewer', 'viewer')
        for target in ('contact.views.run_after_commit', 'reports.views.run_after_commit'):
            patcher = patch(target, side_effect=run_inline)
            patcher.start()
            self.addCleanup(patcher.stop)

    def send(self, message):
        return self.client.post(
            '/api/contact/feedback/', {'name': 'Amina', 'message': message, 'is_processed': True}, format='json'
        )

    def test_help_request_alerts_staff_without_quoting_the_message(self):
        self.assertEqual(self.send('Please help me, he beats me').status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn('beats', mail.outbox[0].body)
        self.client.force_authenticate(self.editor)
        row = self.client.get('/api/contact/feedback/list/').data[0]
        self.assertTrue(row['needs_urgent_attention'])
        self.assertFalse(row['is_processed'])

    def test_ordinary_message_does_not_alert(self):
        self.send('Great website')
        self.assertEqual(mail.outbox, [])

    def test_convert_creates_one_linked_case(self):
        message = FeedbackMessage.objects.create(name='Amina', email='a@example.org', message='Please help me')
        url = f'/api/contact/feedback/{message.pk}/convert/'
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.client.post(url, {}, format='json').status_code, 400)

        data = {'category': 'CHILD_PROTECTION', 'reporting_for': 'CHILD', 'location': 'Gulu', 'notes': 'Urgent'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        report = Report.objects.get()
        self.assertEqual(response.data['report_reference'], report.reference_number)
        self.assertEqual(report.description, 'Please help me')
        self.assertEqual(report.contact_email, 'a@example.org')
        self.assertIn('Urgent', report.notes)
        message.refresh_from_db()
        self.assertTrue(message.is_processed)
        self.assertEqual(message.reviewed_by, self.editor)
        self.assertFalse(message.needs_urgent_attention)

        self.assertEqual(self.client.post(url, data, format='json').status_code, 409)
        self.assertEqual(Report.objects.count(), 1)

    def test_viewer_cannot_convert(self):
        message = FeedbackMessage.objects.create(message='Please help me')
        self.client.force_authenticate(self.viewer)
        response = self.client.post(f'/api/contact/feedback/{message.pk}/convert/', {'category': 'GBV'})
        self.assertEqual(response.status_code, 403)

    def test_report_link_cannot_be_set_by_a_plain_edit(self):
        report = Report.objects.create(category='GBV', description='x')
        message = FeedbackMessage.objects.create(message='Hello')
        self.client.force_authenticate(self.editor)
        self.client.patch(f'/api/contact/feedback/{message.pk}/', {'report': report.pk}, format='json')
        message.refresh_from_db()
        self.assertIsNone(message.report)
