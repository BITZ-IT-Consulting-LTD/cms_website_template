"""
Email notifications for case handling.

Recipients are resolved from the Role/Permission system (whoever holds the
relevant permission), not from role names: roles are editable in the CMS, so a
hardcoded list of names silently stops matching anybody.
"""
import logging
import threading

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import close_old_connections, transaction
from django.db.models import Q

logger = logging.getLogger(__name__)


def users_with_permission(codename):
    """Active users who hold `codename` through their role, or are superusers."""
    from django.contrib.auth import get_user_model

    return (
        get_user_model().objects
        .filter(is_active=True)
        .filter(Q(is_superuser=True) | Q(role__permissions__codename=codename))
        .distinct()
    )


def emails_with_permission(codename):
    return sorted({
        email.strip()
        for email in users_with_permission(codename).values_list('email', flat=True)
        if email and email.strip()
    })


def send_staff_email(subject, body, recipients):
    """Send one staff email. Never raises; returns True only if it was handed over."""
    recipients = [r for r in recipients if r]
    if not recipients:
        logger.warning('No staff email recipients found for "%s".', subject)
        return False
    sender = settings.EMAIL_HOST_USER or settings.DEFAULT_FROM_EMAIL
    try:
        # BCC so staff addresses are not exposed to one another.
        EmailMessage(subject, body, sender, to=[], bcc=recipients).send(fail_silently=False)
        logger.info('Sent "%s" to %d recipient(s).', subject, len(recipients))
        return True
    except Exception:
        logger.exception('Failed to send "%s".', subject)
        return False


def run_after_commit(func, *args):
    """
    Run `func` on a daemon thread once the current transaction has committed,
    so a slow or unreachable mail server never blocks the request and no
    notification goes out for a change that was rolled back.
    """
    def _target():
        close_old_connections()
        try:
            func(*args)
        except Exception:
            logger.exception('Background notification failed.')
        finally:
            close_old_connections()

    transaction.on_commit(lambda: threading.Thread(target=_target, daemon=True).start())


def notify_new_report(report):
    body = (
        f'A new {report.get_category_display()} report has been submitted.\n\n'
        f'Reference Number: {report.reference_number}\n'
        f'Category: {report.get_category_display()}\n'
        f'Anonymous: {"Yes" if report.is_anonymous else "No"}\n'
        f'Location: {report.location or "Not provided"}\n'
        f'Submitted: {report.created_at:%Y-%m-%d %H:%M} UTC\n\n'
        'Please log in to the CMS (Reports & Cases) to review this report.\n'
    )
    return send_staff_email(
        f'New Report Submitted - {report.reference_number}',
        body,
        emails_with_permission('manage_reports'),
    )


def notify_escalated(report, escalated_by):
    """Tell the assigned person, or every case manager when nobody is assigned."""
    assignee = report.assigned_to
    if assignee and assignee.is_active and assignee.email:
        recipients = [assignee.email]
        assigned_line = f'Assigned to: {assignee.get_full_name() or assignee.username}'
    else:
        recipients = emails_with_permission('manage_reports')
        assigned_line = 'Assigned to: nobody yet - please pick this case up'
    body = (
        f'Case {report.reference_number} has been escalated by {escalated_by}.\n\n'
        f'Category: {report.get_category_display()}\n'
        f'{assigned_line}\n\n'
        'Open Reports & Cases > Escalated in the CMS to review it.\n'
    )
    return send_staff_email(f'Case escalated - {report.reference_number}', body, recipients)


def notify_possible_help_request(message_id):
    """
    A contact-form message that reads like a request for help. The message text
    is deliberately left out of the email: it can hold a child's disclosure.
    """
    body = (
        'A message sent through the website contact form may be a request for help.\n\n'
        f'Message number: {message_id}\n\n'
        'Please open General Feedback in the CMS now, read the message and use '
        '"Create case" if it needs follow-up.\n'
    )
    recipients = sorted(
        set(emails_with_permission('manage_feedback')) | set(emails_with_permission('manage_reports'))
    )
    return send_staff_email('URGENT: possible help request in General Feedback', body, recipients)
