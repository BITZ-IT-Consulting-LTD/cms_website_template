from datetime import datetime, timezone as dt_timezone
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from .sauti_helpline_client import (
    HelplineUnavailable, SautiHelplineClient, clean_label, period_bounds,
)

# 1 Dec 2026, midnight in Kampala: the way the helpline stamps a month.
DEC_2026 = '1796072400'
DEC_2025 = '1764536400'


class HelperTests(SimpleTestCase):
    def test_labels(self):
        self.assertEqual(clean_label('^Female'), 'Female')
        self.assertEqual(clean_label('CENTRAL'), 'Central')
        self.assertEqual(clean_label('^0-04'), '0-4')
        self.assertEqual(clean_label(''), 'Not recorded')
        self.assertEqual(clean_label('^Unknown'), 'Not recorded')

    def test_periods_cross_the_year_boundary(self):
        january = datetime(2026, 1, 15, tzinfo=dt_timezone.utc)
        self.assertEqual(period_bounds('last_month', january), ((2025, 12), (2025, 12)))
        self.assertEqual(period_bounds('quarter', january), ((2025, 11), (2026, 1)))
        self.assertEqual(period_bounds('last_year', january), ((2025, 1), (2025, 12)))
        self.assertEqual(period_bounds('all', january), (None, None))

    def test_month_starts_in_kampala_time(self):
        # 31 Dec 22:00 UTC is already January in Kampala.
        self.assertEqual(
            period_bounds('month', datetime(2026, 12, 31, 22, tzinfo=dt_timezone.utc)), ((2027, 1), (2027, 1))
        )


class HelplineTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def fake_report(self, xaxis, yaxis='-'):
        if xaxis == 'cat_0':
            return {'cases': [
                ['Abuse', DEC_2026, '7'], ['Counseling', DEC_2026, '2'],
                ['Information Inquiry', DEC_2025, '3'], ['Abuse', DEC_2025, '5'],
            ]}
        if xaxis.startswith('cat_0,'):
            return {'cases': [
                ['Abuse', '^Female', DEC_2026, '4'], ['Abuse', '^Male', DEC_2026, '3'],
                ['Abuse', '^Female', DEC_2025, '5'], ['Counseling', '^Male', DEC_2026, '2'],
            ]}
        if xaxis == 'status':
            return {'cases': [], 'cases_ctx': [['', '', '', '', '17']]}
        if xaxis == 'reporter_nationality':
            return {'cases': [['', '5'], ['^Ugandan', '10'], ['^Kenyan', '2']]}
        return {'cases': [['0', '9'], ['1', '6']]}

    def fill(self):
        with patch.object(SautiHelplineClient, '_login'), \
                patch.object(SautiHelplineClient, '_report', side_effect=self.fake_report), \
                patch.object(SautiHelplineClient, '_get_json', return_value={'calls_ctx': [['', '', '', '', '99']]}):
            return SautiHelplineClient().refresh()

    def test_period_and_case_type_filtering(self):
        self.assertTrue(self.fill())
        now = datetime(2026, 12, 16, tzinfo=dt_timezone.utc)
        with patch('dashboard.sauti_helpline_client.timezone.localtime', return_value=now):
            data = self.client.get('/api/dashboard/helpline-charts/?period=year&case_type=abuse').data
            last = self.client.get('/api/dashboard/helpline-charts/?period=last_year&case_type=abuse').data
        self.assertEqual(data['mainCategories']['datasets'][0]['data'], [7, 2, 0])
        self.assertEqual(data['categoryBySex']['labels'], ['Female', 'Male'])
        self.assertEqual(data['categoryBySex']['datasets'][0], {'label': 'Abuse cases', 'data': [4, 3]})
        self.assertEqual(last['categoryBySex']['datasets'][0]['data'], [5])

    def test_headline_figures(self):
        self.fill()
        stats = self.client.get('/api/dashboard/helpline-stats/').data
        self.assertEqual(stats['total_calls'], 99)
        self.assertEqual(stats['total_cases'], 17)
        self.assertEqual(stats['total_gbv_cases'], 6)
        self.assertEqual(stats['total_migrant_workers'], 2)

    def test_failed_refresh_keeps_the_last_good_figures(self):
        self.fill()
        with patch.object(SautiHelplineClient, '_login', side_effect=HelplineUnavailable('down')):
            self.assertIsNone(SautiHelplineClient().refresh())
        self.assertEqual(self.client.get('/api/dashboard/helpline-stats/').data['total_calls'], 99)

    def test_unavailable_with_nothing_saved_says_so(self):
        with patch.object(SautiHelplineClient, '_login', side_effect=HelplineUnavailable('down')):
            self.assertEqual(self.client.get('/api/dashboard/helpline-stats/').status_code, 503)
            self.assertEqual(self.client.get('/api/dashboard/helpline-charts/').status_code, 503)

    def test_unknown_options_are_rejected(self):
        self.assertEqual(self.client.get('/api/dashboard/helpline-charts/?period=decade').status_code, 400)
        self.assertEqual(self.client.get('/api/dashboard/helpline-charts/?case_type=x').status_code, 400)
