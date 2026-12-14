"""Management command to seed default Stockora masters, settings, and admin user in PostgreSQL."""
from django.core.management.base import BaseCommand
from settings_app.bootstrap import seed_defaults


class Command(BaseCommand):
    help = 'Initialize default Stockora categories, units, payment modes, settings, and admin user in PostgreSQL.'

    def handle(self, *args, **options):
        seed_defaults()
        self.stdout.write(
            self.style.SUCCESS('Stockora PostgreSQL database defaults initialized successfully.')
        )
