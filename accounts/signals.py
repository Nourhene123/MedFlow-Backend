from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db.utils import OperationalError, ProgrammingError
import os

User = get_user_model()

@receiver(post_migrate)
def create_default_admin(sender, **kwargs):
    # Only run when the accounts app has just been migrated
    if getattr(sender, "name", "") != "accounts":
        return

    admin_email = os.getenv("ADMIN_EMAIL", "admin@medflow.com")
    admin_password = os.getenv("ADMIN_PASSWORD", "admin123")

    try:
        if not User.objects.filter(email=admin_email).exists():
            User.objects.create_superuser(
                email=admin_email,
                firstname="Admin",
                lastname="Admin",
                password=admin_password,
                user_type="ADMIN",   # use user_type (your model) not 'role'
                is_active=True,
                is_super_admin=True
            )
            print(f"Default admin created: {admin_email}")
        else:
            print(f"Admin already exists: {admin_email}")
    except (OperationalError, ProgrammingError):
        # DB may not be ready during some operations; skip silently
        pass