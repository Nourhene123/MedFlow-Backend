# accounts/signals.py
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db.utils import OperationalError, ProgrammingError
import os

User = get_user_model()

@receiver(post_migrate)
def create_default_admin(sender, **kwargs):
    # Only create the default admin when the accounts app migrations run.
    if getattr(sender, "name", "") != "accounts":
        return

    admin_email = os.getenv("ADMIN_EMAIL", "admin@medflow.com")
    admin_password = os.getenv("ADMIN_PASSWORD", "admin123")

    try:
        if not User.objects.filter(email=admin_email).exists():
            User.objects.create_superuser(
                email=admin_email,
                password=admin_password,
                firstname="Admin",
                lastname="Admin",
                user_type="ADMIN",
                is_active=True,
                is_super_admin=True
            )
            print(f"Default admin created: {admin_email}")
    except (OperationalError, ProgrammingError):
        pass