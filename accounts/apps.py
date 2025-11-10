from django.apps import AppConfig

class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        import sys
        # Ensure signal handlers are registered even during migrate
        from . import signals  # registers post_migrate handler

        # Avoid performing DB writes during makemigrations/collectstatic/test
        if any(cmd in sys.argv for cmd in ('makemigrations', 'collectstatic', 'test')):
            return

        # Do not run DB write logic here; keep data creation in post_migrate signal
