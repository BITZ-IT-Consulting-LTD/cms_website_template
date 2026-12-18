"""
Sends website reports to the OpenCHS helpline.

Each report becomes a message on the helpline's "Other Channels" page, under the
channel OPENCHS_CHANNEL ("WEBSITE"). A counsellor reads it there and opens the
case. Nothing comes back yet: progress on the helpline is not copied to the CMS.

* The report is always saved in the CMS first. Sending happens afterwards, off
  the request, so a helpline problem never affects the person reporting.
* A failed send stays PENDING and `send_reports_to_helpline` (run every minute
  by the scheduler) tries again until it is accepted.
* The helpline does not reject repeats, so before a retry we ask whether the
  message already arrived. Its reply to the first try may simply have been lost.

Names, phone numbers and descriptions must never be written to the log here.
"""
import base64
import logging
import unicodedata
from datetime import timedelta

import requests
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .models import Report

logger = logging.getLogger(__name__)

TIMEOUT = (5, 20)  # connect, read

if settings.OPENCHS_VERIFY_SSL is False:
    # Chosen on purpose in the settings; without this every send logs a warning.
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def reach_error(e):
    """Says why the helpline could not be reached, without any report details."""
    if isinstance(e, requests.exceptions.SSLError):
        return ('Could not reach the helpline: its security certificate was not accepted '
                '(set OPENCHS_VERIFY_SSL)')
    return f'Could not reach the helpline ({type(e).__name__})'
MAX_WAIT_MINUTES = 60
# A send still running after this long is taken to have died with its process.
IN_PROGRESS_FOR = timedelta(minutes=2)

INCIDENT_TYPES = {
    'EXPLOITATION': 'Exploitation',
    'NEGLECT': 'Neglect',
    'ECONOMIC_VIOLENCE': 'Economic Violence',
    'EMOTIONAL_PSYCHOLOGICAL': 'Emotional & Psychological Abuse',
    'HARMFUL_TRADITIONAL': 'Harmful Traditional Practices',
    'MURDER': 'Murder',
    'ONLINE_SEXUAL': 'Online Sexual Abuse & Violence',
    'PHYSICAL_VIOLENCE': 'Physical Violence',
    'SEXUAL_VIOLENCE': 'Sexual Violence',
    'THREATENING_VIOLENCE': 'Threatening Violence',
    'TRAFFICKING': 'Trafficking in Persons',
}

_PLAIN = str.maketrans({
    '\u2018': "'", '\u2019': "'", '\u201c': '"', '\u201d': '"',
    '\u2013': '-', '\u2014': '-', '\u2026': '...', '\u00a0': ' ',
    '\u014b': 'ng', '\u014a': 'Ng',
})


class HelplineError(Exception):
    """The helpline could not be reached or did not accept the message."""


def is_configured():
    return bool(settings.OPENCHS_API_URL and settings.OPENCHS_USERNAME and settings.OPENCHS_PASSWORD)


def plain_text(text):
    """
    The helpline page shows anything outside plain Latin letters as garbage, so
    curly quotes and accents are simplified. The CMS keeps the original. Other
    scripts are left alone rather than dropped.
    """
    decomposed = unicodedata.normalize('NFKD', str(text or '').translate(_PLAIN))
    simple = ''.join(c for c in decomposed if not unicodedata.combining(c))
    return simple if simple.isascii() else unicodedata.normalize('NFC', str(text).translate(_PLAIN))


def build_text(report):
    """
    What the counsellor reads. The labels are the ones on the helpline's own case
    form, so each line can be copied to the matching field. The helpline calls
    the victim the "client".
    """
    for_self = report.reporting_for == Report.ReportingFor.SELF
    incident = INCIDENT_TYPES.get(report.incident_type, report.incident_type)
    people = [p for p in (report.affected_persons or []) if isinstance(p, dict)]
    # On a self-report the form only asks for one name: the affected person's.
    reporter_name = report.contact_name or (people[0].get('name') if for_self and people else '')

    if for_self:
        first = people[0] if people else {}
        reporter_age, reporter_sex, relationship = first.get('age'), first.get('gender'), 'Self'
    else:
        reporter_age, reporter_sex = report.reporter_age, report.reporter_gender
        relationship = report.relationship_to_victim

    def years(age):
        return f'{age} years' if age not in (None, '') else 'Not given'

    lines = [
        f'WEBSITE REPORT {report.reference_number}',
        f'Date Reported: {timezone.localtime(report.created_at):%d %b %Y %H:%M}',
        f'Case Category: {report.get_category_display()}' + (f' - {incident}' if incident else ''),
        f'Reporting For: {report.get_reporting_for_display()}',
        '',
        'REPORTER DETAILS',
        f'Reporter Name: {reporter_name or "Not given"}',
        f'Reporter Age: {years(reporter_age)}',
        f'Reporter Sex: {str(reporter_sex or "Not given").capitalize()}',
        f'Reporter Phone: {report.contact_phone or "Not given"}',
        f'Alternative Contact: {report.alternative_contact or "Not given"}',
        f'Reporter is also a Client: {"Yes" if for_self else "No"}',
        f"Reporter's Relationship with Client: {relationship or 'Not given'}",
        'Safe to Call: Not asked on the website form',
    ]
    for number, p in enumerate(people or [{}], start=1):
        lines += [
            '',
            'CLIENT (VICTIM) DETAILS' + (f' {number}' if len(people) > 1 else ''),
            f'Client Name: {p.get("name") or "Not given"}',
            f'Client Age: {years(p.get("age"))}',
            f'Client Sex: {str(p.get("gender") or "Not given").capitalize()}',
        ]
    lines += [
        f'Current Location: {report.victim_location or "Not given"}',
        '',
        'PERPETRATOR DETAILS',
        f"Perpetrator's Name: {report.perpetrator_name or 'Not given'}",
        '',
        'INCIDENT DETAILS',
        f'Incident Location: {report.location or "Not given"}',
        '',
        'CASE NARRATIVE',
        report.description,
    ]
    return plain_text('\n'.join(lines))


def build_message(report):
    return {
        'channel': settings.OPENCHS_CHANNEL,
        'timestamp': str(int(report.created_at.timestamp())),
        'session_id': report.reference_number,
        'message_id': report.reference_number,
        'from': report.contact_phone or report.reference_number,
        'message': base64.b64encode(build_text(report).encode('utf-8')).decode('ascii'),
        'mime': 'text/plain',
    }


def _call(method, **kwargs):
    path = 'msg/' if method == 'POST' else 'messages/'
    try:
        response = requests.request(
            method, f"{settings.OPENCHS_API_URL.rstrip('/')}/{path}",
            auth=(settings.OPENCHS_USERNAME, settings.OPENCHS_PASSWORD),
            headers={'Accept': 'application/json'},
            timeout=TIMEOUT, allow_redirects=False, verify=settings.OPENCHS_VERIFY_SSL, **kwargs,
        )
    except requests.RequestException as e:
        # Only the kind of failure: the message itself can hold case details.
        raise HelplineError(reach_error(e)) from e
    if response.status_code not in (200, 201):
        reason = ''
        try:
            reason = str(response.json()['errors'][0][1])
        except (ValueError, KeyError, IndexError, TypeError):
            pass
        raise HelplineError(f'The helpline answered {response.status_code}. {reason}'.strip()[:200])
    try:
        rows = response.json()['messages']
        return [str(row[0]) for row in rows]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        raise HelplineError('The helpline gave an unexpected answer') from e


def _deliver(report, is_retry):
    """Returns the helpline's message number."""
    if is_retry:
        existing = _call('GET', params={
            'src': settings.OPENCHS_CHANNEL, 'src_uid': report.reference_number,
        })
        if existing:
            return existing[-1]
    ids = _call('POST', json=build_message(report))
    if not ids:
        raise HelplineError('The helpline did not confirm the message')
    return ids[0]


def send_report(report_id):
    """
    Try once to send a waiting report. Never raises; True if it is delivered.

    The row is claimed with a conditional update so the web process and the
    scheduler cannot send the same report at the same time.
    """
    if not is_configured():
        return False
    report = Report.objects.filter(pk=report_id, helpline_status=Report.HelplineStatus.PENDING).first()
    if not report:
        return False
    waiting = Report.objects.filter(pk=report.pk, helpline_status=Report.HelplineStatus.PENDING)
    claimed = waiting.filter(helpline_attempts=report.helpline_attempts).update(
        helpline_attempts=report.helpline_attempts + 1, helpline_last_attempt_at=timezone.now(),
    )
    if not claimed:
        return False
    try:
        message_id = _deliver(report, is_retry=report.helpline_attempts > 0)
    except Exception as e:
        error = str(e) if isinstance(e, HelplineError) else f'Could not be sent ({type(e).__name__})'
        waiting.update(helpline_error=error)
        logger.error('Report %s not sent to the helpline: %s', report.reference_number, error)
        return False
    # update() leaves the rest of the row alone, so edits made meanwhile survive.
    waiting.update(
        helpline_status=Report.HelplineStatus.SENT, helpline_sent_at=timezone.now(),
        helpline_message_id=message_id, helpline_error='',
    )
    logger.info('Report %s sent to the helpline as message %s', report.reference_number, message_id)
    return True


def queue_report(report_id):
    """Mark a report that is not on the helpline yet as waiting to be sent."""
    Report.objects.filter(pk=report_id).exclude(
        helpline_status=Report.HelplineStatus.SENT
    ).update(helpline_status=Report.HelplineStatus.PENDING)


def send_due_reports(limit=50):
    """Retry waiting reports, waiting longer after each failure (at most an hour)."""
    if not is_configured():
        return 0, 0
    now = timezone.now()
    sent = tried = 0
    waiting = (
        Report.objects.filter(helpline_status=Report.HelplineStatus.PENDING)
        .filter(Q(helpline_last_attempt_at__isnull=True) | Q(helpline_last_attempt_at__lte=now - IN_PROGRESS_FOR))
        .order_by('created_at')
        .values_list('pk', 'created_at', 'helpline_attempts', 'helpline_last_attempt_at')
    )
    for pk, created_at, attempts, last_attempt in waiting:
        if tried >= limit:
            break
        wait = timedelta(minutes=min(2 ** min(attempts, 6), MAX_WAIT_MINUTES))
        # A brand-new report is being sent by the web process right now.
        if now - (last_attempt or created_at) < (wait if last_attempt else timedelta(seconds=30)):
            continue
        tried += 1
        sent += send_report(pk)
    return sent, tried
