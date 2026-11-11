"""Create (or reset) the demo accounts used to try the API."""
from django.core.management.base import BaseCommand

from monitoring.models import User

# username -> (password, role, is_staff, is_superuser)
DEMO_ACCOUNTS = {
    "lin": ("123", User.Role.ADMIN, True, True),
    "senai.admin": ("senai123", User.Role.ADMIN, True, True),
    "senai": ("senai123", User.Role.USER, False, False),
}


class Command(BaseCommand):
    help = "Create or reset the demo users (administrators and a regular user)."

    def handle(self, *args, **options):
        for username, (password, role, is_staff, is_superuser) in DEMO_ACCOUNTS.items():
            user, created = User.objects.get_or_create(username=username)
            user.role = role
            user.is_staff = is_staff
            user.is_superuser = is_superuser
            user.is_active = True
            user.set_password(password)
            user.save()

            verb = "created" if created else "reset"
            self.stdout.write(self.style.SUCCESS(f"{verb}: {username} ({role})"))
