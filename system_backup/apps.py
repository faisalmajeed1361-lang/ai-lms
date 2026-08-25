from django.apps import AppConfig


class SystemBackupConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"

    name = "system_backup"

    verbose_name = "System Backup and Restore"