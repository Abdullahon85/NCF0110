"""Commands the Docker container runs by itself (docker-entrypoint.sh)."""

import os
import tempfile
import time
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

User = get_user_model()


class EnsureAdminTests(TestCase):
    def run_command(self, **environ):
        out = StringIO()
        clean = {k: v for k, v in os.environ.items() if not k.startswith("ADMIN_")}
        with mock.patch.dict(os.environ, {**clean, **environ}, clear=True):
            call_command("ensure_admin", stdout=out)
        return out.getvalue()

    def test_creates_admin_from_environment(self):
        out = self.run_command(ADMIN_USERNAME="boss", ADMIN_PASSWORD="Kamera-2026-xyz")
        user = User.objects.get(username="boss")
        self.assertTrue(user.is_superuser and user.is_staff)
        self.assertTrue(user.check_password("Kamera-2026-xyz"))
        self.assertNotIn("Kamera-2026-xyz", out)

    def test_generates_password_and_prints_it_once(self):
        out = self.run_command()
        password = out.split("password: ")[1].split()[0]
        self.assertTrue(User.objects.get(username="admin").check_password(password))
        self.assertEqual(self.run_command(), "")

    def test_existing_admin_is_never_changed(self):
        User.objects.create_superuser("owner", password="Old-password-77")
        self.run_command(ADMIN_USERNAME="owner", ADMIN_PASSWORD="Other-password-88")
        self.assertTrue(User.objects.get(username="owner").check_password("Old-password-77"))
        self.assertEqual(User.objects.count(), 1)

    def test_weak_password_is_refused(self):
        with self.assertRaises(CommandError):
            self.run_command(ADMIN_PASSWORD="12345678")
        self.assertFalse(User.objects.exists())

    def test_username_taken_by_ordinary_user_is_refused(self):
        User.objects.create_user("admin", password="Kamera-2026-xyz")
        with self.assertRaises(CommandError):
            self.run_command()


class SharedAddressTests(TestCase):
    def test_reading_limit_allows_many_visitors_behind_one_address(self):
        for scope, throttle in (("anon", AnonRateThrottle), ("user", UserRateThrottle)):
            requests, seconds = throttle().parse_rate(
                settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"][scope]
            )
            self.assertGreaterEqual(requests, 600)
            self.assertEqual(seconds, 60)


class MaintenanceTests(TestCase):
    def run_command(self, folder):
        with (
            mock.patch("api.management.commands.maintenance.backup_folder", return_value=folder),
            mock.patch("api.management.commands.maintenance.call_command") as call,
        ):
            call_command("maintenance", stdout=StringIO())
        return [c.args[0] for c in call.call_args_list]

    def test_runs_when_there_is_no_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                self.run_command(Path(tmp, "backups")), ["backup_db", "flushexpiredtokens"]
            )

    def test_once_a_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp, "db-20261223-100000.sqlite3")
            copy.write_bytes(b"x")
            self.assertEqual(self.run_command(Path(tmp)), [])
            yesterday = time.time() - 25 * 3600
            os.utime(copy, (yesterday, yesterday))
            self.assertEqual(self.run_command(Path(tmp)), ["backup_db", "flushexpiredtokens"])
