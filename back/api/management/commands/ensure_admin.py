"""Create the first administrator of the site. Run by the Docker container on every start.

    ADMIN_USERNAME   login of the first administrator (default: admin)
    ADMIN_PASSWORD   its password; empty = a random one is generated and printed ONCE (docker logs)

Does nothing when an administrator already exists, so a changed password is never overwritten.
"""

import os
import secrets

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the first administrator if there is none (ADMIN_USERNAME, ADMIN_PASSWORD)."

    def handle(self, *args, **options):
        User = get_user_model()
        if User.objects.filter(is_superuser=True).exists():
            return
        username = os.environ.get("ADMIN_USERNAME", "").strip() or "admin"
        password = os.environ.get("ADMIN_PASSWORD", "")
        generated = not password
        if generated:
            password = secrets.token_urlsafe(12)
        else:
            try:
                validate_password(password, User(username=username))
            except ValidationError as error:
                raise CommandError("ADMIN_PASSWORD: " + " ".join(error.messages)) from None
        if User.objects.filter(username=username).exists():
            raise CommandError(
                f"User {username!r} exists but is not an administrator; set another ADMIN_USERNAME."
            )
        User.objects.create_superuser(username, password=password)
        self.stdout.write(f"First administrator created. login: {username}")
        if generated:
            self.stdout.write(f"password: {password}  (shown once; change it in the admin panel)")
