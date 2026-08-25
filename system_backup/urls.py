
from django.urls import path

from . import views


urlpatterns = [
    path(
        "",
        views.backup_restore,
        name="backup_restore",
    ),
    path(
        "create/",
        views.create_backup,
        name="create_backup",
    ),
    path(
        "download/<str:backup_name>/",
        views.download_backup,
        name="download_backup",
    ),
    path(
        "restore/<str:backup_name>/",
        views.restore_backup,
        name="restore_backup",
    ),
]