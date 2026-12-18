"""
Client for the external Sauti helpline system (calls and cases).

How the figures are served
--------------------------
The helpline answers each question in one to four seconds, so nothing on the
public site waits for it when that can be avoided:

* one snapshot holds the headline figures plus every case by month, case type
  and gender/region/age/district. Any date range or case type is then worked
  out from that snapshot without another call;
* a snapshot is fresh for FRESH_FOR. After that visitors still get it straight
  away while it is refreshed in the background, and it is kept for KEEP_FOR so
  a helpline outage shows the last known figures rather than zeros.

The scheduler keeps the snapshot warm (`refresh_helpline_stats`).
"""
import logging
import re
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests
from django.conf import settings
from django.core.cache import cache
from django.db import close_old_connections
from django.utils import timezone
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)


class HelplineUnavailable(Exception):
    """The helpline could not be reached, or gave an incomplete answer."""


# The helpline's own case types -> the three the public site reports on.
# Everything else (a few dozen odd records) is counted as "Other".
CASE_TYPES = {
    'abuse': 'Abuse',
    'counselling': 'Counselling',
    'information': 'Information and Inquiry',
    'other': 'Other',
}
_CASE_TYPE_BY_SOURCE = {
    'abuse': 'abuse',
    'counseling': 'counselling',
    'counselling': 'counselling',
    'information inquiry': 'information',
}

DIMENSIONS = {
    'categoryBySex': 'clients^contact_sex',
    'categoryByRegion': 'clients^contact_location_0',
    'categoryByAgeGroup': 'clients^contact_age_group',
    'categoryByDistrict': 'clients^contact_location_1',
}

PERIODS = ('month', 'last_month', 'quarter', 'half', 'year', 'last_year', 'all')

NOT_RECORDED = 'Not recorded'
_LABELS = {'': NOT_RECORDED, 'unknown': NOT_RECORDED, 'hermaphrodites': 'Intersex'}
TOP_DISTRICTS = 10


def clean_label(raw) -> str:
    """'^Female' -> 'Female', 'CENTRAL' -> 'Central', '^0-04' -> '0-4'."""
    text = str(raw or '').strip().lstrip('^').strip()
    if text.lower() in _LABELS:
        return _LABELS[text.lower()]
    if text.isupper():
        text = text.title()
    return re.sub(r'\b0(\d)', r'\1', text)


def period_bounds(period: str, now: Optional[datetime] = None):
    """
    First and last month of a period as (year, month) pairs, both inclusive, or
    (None, None) for all time. The helpline counts by calendar month, so every
    period is a whole number of months.
    """
    now = timezone.localtime(now) if now else timezone.localtime()
    this_month = now.year * 12 + now.month - 1

    def month(index):
        return index // 12, index % 12 + 1

    if period == 'month':
        return month(this_month), month(this_month)
    if period == 'last_month':
        return month(this_month - 1), month(this_month - 1)
    if period == 'quarter':
        return month(this_month - 2), month(this_month)
    if period == 'half':
        return month(this_month - 5), month(this_month)
    if period == 'year':
        return (now.year, 1), (now.year, 12)
    if period == 'last_year':
        return (now.year - 1, 1), (now.year - 1, 12)
    return None, None


class SautiHelplineClient:
    """Fetches statistics from the Sauti helpline system."""

    SESSION_CACHE_KEY = 'sauti_session_cookie'
    SESSION_CACHE_TIMEOUT = 3600
    SNAPSHOT_KEY = 'sauti_helpline_snapshot_v1'
    LOCK_KEY = 'sauti_helpline_snapshot_lock'
    FRESH_FOR = 10 * 60
    KEEP_FOR = 7 * 24 * 60 * 60
    LOCK_FOR = 3 * 60
    TIMEOUT = 20

    _HEADERS = {'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'}

    def __init__(self):
        self.base_url = settings.HELPLINE_BASE_URL.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        # The government server's certificate does not validate.
        self.session.verify = False
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    # ------------------------------------------------------------------ login

    def _login(self):
        """Reuse the cached session if it still works, otherwise sign in."""
        cookies = cache.get(self.SESSION_CACHE_KEY)
        if cookies:
            self.session.cookies.update(cookies)
            if self._use_all_dates():
                return
            cache.delete(self.SESSION_CACHE_KEY)
            self.session.cookies.clear()

        try:
            self.session.get(f'{self.base_url}/helpline/', timeout=self.TIMEOUT)
            response = self.session.post(
                f'{self.base_url}/api/',
                auth=HTTPBasicAuth(settings.HELPLINE_USERNAME, settings.HELPLINE_PASSWORD),
                timeout=self.TIMEOUT,
            )
        except requests.RequestException as e:
            raise HelplineUnavailable(f'could not reach the helpline: {e}') from e

        if response.status_code != 200 or not self._use_all_dates():
            raise HelplineUnavailable(f'helpline sign-in failed (status {response.status_code})')
        cache.set(self.SESSION_CACHE_KEY, dict(self.session.cookies), self.SESSION_CACHE_TIMEOUT)

    def _use_all_dates(self) -> bool:
        """
        Set the session's date filter to "all" (it is remembered on their side
        and applies to every later query). Doubles as the "is this session
        still signed in?" check.
        """
        try:
            response = self.session.get(
                f'{self.base_url}/api/dash/',
                params={'dash_period': 'all', 'dash_gbv': 'both', 'dash_src': 'all'},
                headers=self._HEADERS, timeout=self.TIMEOUT,
            )
            return response.status_code == 200 and 'case_source' in response.json()
        except (requests.RequestException, ValueError):
            return False

    # ---------------------------------------------------------------- queries

    def _get_json(self, path: str, params: Optional[dict] = None) -> dict:
        try:
            response = self.session.get(
                f'{self.base_url}{path}', params=params, headers=self._HEADERS, timeout=self.TIMEOUT
            )
            if response.status_code != 200:
                raise HelplineUnavailable(f'{path} answered {response.status_code}')
            return response.json()
        except (requests.RequestException, ValueError) as e:
            raise HelplineUnavailable(f'{path} failed: {e}') from e

    def _report(self, xaxis: str, yaxis: str = '-') -> dict:
        data = self._get_json('/api/cases/', {
            '_title': 'all_cases', 'metrics': 'case_count', 'type': 'bar', 'stacked': 'stacked',
            'xaxis': xaxis, 'yaxis': yaxis, 'rpt': 'case_count',
        })
        if not isinstance(data.get('cases'), list):
            raise HelplineUnavailable(f'no data for {xaxis}')
        return data

    @staticmethod
    def _context_total(data: dict, key: str) -> int:
        try:
            return int(data[key][0][4])
        except (KeyError, IndexError, TypeError, ValueError) as e:
            raise HelplineUnavailable(f'unexpected {key} in helpline answer') from e

    @staticmethod
    def _flagged(data: dict) -> int:
        """Count for the row whose flag is "1" in a yes/no breakdown."""
        return sum(int(float(r[1])) for r in data['cases'] if len(r) >= 2 and str(r[0]).strip() == '1')

    def _monthly(self, xaxis: str) -> List[list]:
        """
        [case type, label, year*100+month, count] rows for one breakdown.

        Any failure raises instead of being skipped: a half-filled snapshot
        would publish wrong totals.
        """
        rows: Dict[tuple, int] = {}
        for row in self._report(xaxis, yaxis='mn')['cases']:
            try:
                *keys, stamp, count = row
                when = datetime.fromtimestamp(int(stamp), tz=timezone.get_default_timezone())
                count = int(float(count))
            except (TypeError, ValueError):
                continue
            case_type = _CASE_TYPE_BY_SOURCE.get(str(keys[0]).strip().lower(), 'other')
            label = clean_label(keys[1]) if len(keys) > 1 else ''
            key = (case_type, label, when.year * 100 + when.month)
            rows[key] = rows.get(key, 0) + count
        if not rows:
            raise HelplineUnavailable(f'no monthly data for {xaxis}')
        return [[*key, count] for key, count in rows.items()]

    def _build_snapshot(self) -> Dict[str, Any]:
        self._login()
        nationality = self._report('reporter_nationality')['cases']
        snapshot = {
            'fetched_at': time.time(),
            'stats': {
                'total_calls': self._context_total(self._get_json('/api/calls/'), 'calls_ctx'),
                'total_cases': self._context_total(self._report('status'), 'cases_ctx'),
                'total_gbv_cases': self._flagged(self._report('gbv_related')),
                'total_sea_cases': self._flagged(self._report('is_psea')),
                # Reporters whose nationality is recorded and is not Ugandan.
                'total_migrant_workers': sum(
                    int(float(r[1])) for r in nationality
                    if len(r) >= 2 and str(r[0]).strip() not in ('', '^Ugandan')
                ),
                'data_source': 'live_report_api',
            },
            'main': self._monthly('cat_0'),
            'breakdowns': {
                key: self._monthly(f'cat_0,{field}') for key, field in DIMENSIONS.items()
            },
        }
        return snapshot

    # --------------------------------------------------------------- snapshot

    def refresh(self) -> Optional[Dict[str, Any]]:
        """Fetch a new snapshot. Returns None (and keeps the old one) on failure."""
        # Only one process refreshes at a time.
        if not cache.add(self.LOCK_KEY, '1', self.LOCK_FOR):
            return None
        try:
            snapshot = self._build_snapshot()
            cache.set(self.SNAPSHOT_KEY, snapshot, self.KEEP_FOR)
            logger.info('Helpline statistics refreshed.')
            return snapshot
        except HelplineUnavailable as e:
            logger.warning('Helpline statistics not refreshed: %s', e)
            return None
        except Exception:
            logger.exception('Helpline statistics not refreshed.')
            return None
        finally:
            cache.delete(self.LOCK_KEY)

    def _refresh_in_background(self):
        def target():
            close_old_connections()
            try:
                # Its own client: a requests session is not safe to share
                # between this thread and whatever request comes next.
                SautiHelplineClient().refresh()
            finally:
                close_old_connections()
        threading.Thread(target=target, daemon=True).start()

    def snapshot(self) -> Optional[Dict[str, Any]]:
        saved = cache.get(self.SNAPSHOT_KEY)
        if saved:
            if time.time() - saved['fetched_at'] > self.FRESH_FOR and not cache.get(self.LOCK_KEY):
                self._refresh_in_background()
            return saved

        # Nothing saved yet (first visit after a deploy): this one has to wait.
        fresh = SautiHelplineClient().refresh()
        if fresh:
            return fresh
        # Another visitor may be fetching it already; wait for theirs.
        for _ in range(40):
            if not cache.get(self.LOCK_KEY):
                break
            time.sleep(0.5)
        return cache.get(self.SNAPSHOT_KEY)

    # ------------------------------------------------------------------ public

    def fetch_case_statistics(self) -> Optional[Dict[str, Any]]:
        snapshot = self.snapshot()
        return snapshot['stats'] if snapshot else None

    def fetch_chart_data(self, period: str = 'all', case_type: str = 'all') -> Optional[Dict[str, Any]]:
        """
        Chart.js-shaped data for one date range.

        `mainCategories` always covers every case type; the four breakdowns are
        limited to `case_type`.
        """
        snapshot = self.snapshot()
        if not snapshot:
            return None

        start, end = period_bounds(period)
        start = start[0] * 100 + start[1] if start else 0
        end = end[0] * 100 + end[1] if end else 999999
        series = f'{CASE_TYPES[case_type]} cases' if case_type in CASE_TYPES else 'All cases'

        main = dict.fromkeys(CASE_TYPES, 0)
        for row_type, _, month, count in snapshot['main']:
            if start <= month <= end:
                main[row_type] += count
        shown = [k for k in CASE_TYPES if k != 'other' or main[k]]

        charts = {
            'mainCategories': {
                'labels': [CASE_TYPES[k] for k in shown],
                'datasets': [{'label': 'Cases', 'data': [main[k] for k in shown]}],
            },
            'period': period,
            'case_type': case_type,
            'updated_at': datetime.fromtimestamp(
                snapshot['fetched_at'], tz=timezone.get_default_timezone()
            ).isoformat(),
        }
        for key, rows in snapshot['breakdowns'].items():
            totals: Dict[str, int] = {}
            for row_type, label, month, count in rows:
                if start <= month <= end and case_type in ('all', row_type):
                    totals[label] = totals.get(label, 0) + count
            labels = self._ordered_labels(key, totals)
            charts[key] = {
                'labels': labels,
                'datasets': [{'label': series, 'data': [totals[label] for label in labels]}],
            }
        return charts

    @staticmethod
    def _ordered_labels(key: str, totals: Dict[str, int]) -> List[str]:
        if key == 'categoryByDistrict':
            ranked = sorted((l for l in totals if l != NOT_RECORDED), key=lambda l: -totals[l])
            return ranked[:TOP_DISTRICTS]
        if key == 'categoryByAgeGroup':
            # Youngest to oldest; "Above 60" sorts by its number too.
            def order(label):
                number = re.search(r'\d+', label)
                return int(number.group()) if number else 999
            return sorted(totals, key=lambda l: (l == NOT_RECORDED, order(l)))
        return sorted(totals, key=lambda l: (l == NOT_RECORDED, -totals[l]))


def get_helpline_client() -> SautiHelplineClient:
    return SautiHelplineClient()
