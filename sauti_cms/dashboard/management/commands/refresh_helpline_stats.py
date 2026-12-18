import time

from django.core.cache import cache
from django.core.management.base import BaseCommand

from dashboard.sauti_helpline_client import SautiHelplineClient


class Command(BaseCommand):
    help = 'Refreshes the saved helpline statistics when they are about to go stale.'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Refresh even if still fresh.')

    def handle(self, *args, **options):
        client = SautiHelplineClient()
        saved = cache.get(client.SNAPSHOT_KEY)
        # The scheduler runs every minute; refresh two minutes before expiry.
        if saved and not options['force'] and time.time() - saved['fetched_at'] < client.FRESH_FOR - 120:
            return
        if client.refresh():
            self.stdout.write(self.style.SUCCESS('Helpline statistics refreshed.'))
        else:
            self.stdout.write(self.style.WARNING('Helpline statistics not refreshed (see log).'))
