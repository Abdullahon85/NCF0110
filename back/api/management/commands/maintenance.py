"""Daily housekeeping. The Docker container calls it every hour; it acts once in 24 hours:
a fresh database copy (the 14 newest are kept) and removal of expired login tokens."""

from django.core.management import call_command
from django.core.management.base import BaseCommand

from api.management.commands.backup_db import backup_folder, is_fresh


class Command(BaseCommand):
    help = "Once a day: back up the database and delete expired tokens."

    def handle(self, *args, **options):
        if is_fresh(backup_folder(), hours=24):
            return
        call_command("backup_db", keep=14)
        call_command("flushexpiredtokens")
