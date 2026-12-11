from django.apps import AppConfig
from django.db.models.signals import post_migrate


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Аккаунты"

    def ready(self):
        from accounts.setup import create_manager_group

        post_migrate.connect(create_manager_group, sender=self)
