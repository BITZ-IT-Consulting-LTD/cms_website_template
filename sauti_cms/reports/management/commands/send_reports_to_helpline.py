from django.core.management.base import BaseCommand

from reports.openchs import send_due_reports


class Command(BaseCommand):
    help = 'Sends reports the helpline has not received yet. Run every minute by the scheduler.'

    def handle(self, *args, **options):
        sent, tried = send_due_reports()
        if tried:
            self.stdout.write(f'Reports sent to the helpline: {sent} of {tried}.')
