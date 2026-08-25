from pathlib import Path
import shutil

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db import connections
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST


def _admin_user(user):
    return user.is_authenticated and (
        user.is_superuser
        or user.is_staff
        or user.role == "admin"
    )


def _backup_directory():
    backup_directory = Path(settings.BASE_DIR) / "backups"

    backup_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    return backup_directory


def _database_path():
    database_name = settings.DATABASES["default"]["NAME"]

    return Path(database_name)


def _safe_backup_path(backup_name):
    safe_name = Path(backup_name).name

    if safe_name != backup_name:
        raise Http404("Invalid backup file.")

    if not safe_name.endswith(".sqlite3"):
        raise Http404("Invalid backup file.")

    backup_path = _backup_directory() / safe_name

    if not backup_path.exists():
        raise Http404("Backup file not found.")

    return backup_path


def _create_database_backup(prefix="ai_lms_backup"):
    source_database = _database_path()

    if not source_database.exists():
        raise Http404("Database file not found.")

    timestamp = timezone.localtime().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    backup_name = (
        f"{prefix}_{timestamp}.sqlite3"
    )

    backup_path = _backup_directory() / backup_name

    connections.close_all()

    shutil.copy2(
        source_database,
        backup_path,
    )

    return backup_path


@user_passes_test(_admin_user)
def backup_restore(request):
    backup_files = sorted(
        _backup_directory().glob("*.sqlite3"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )

    return render(
        request,
        "system_backup/admin_backup_restore.html",
        {
            "backup_files": backup_files,
        },
    )


@user_passes_test(_admin_user)
@require_POST
def create_backup(request):
    backup_path = _create_database_backup()

    messages.success(
        request,
        (
            "Database backup successfully create ho gaya: "
            f"{backup_path.name}"
        ),
    )

    return redirect("backup_restore")


@user_passes_test(_admin_user)
@require_GET
def download_backup(request, backup_name):
    backup_path = _safe_backup_path(backup_name)

    return FileResponse(
        backup_path.open("rb"),
        as_attachment=True,
        filename=backup_path.name,
    )


@user_passes_test(_admin_user)
@require_POST
def restore_backup(request, backup_name):
    selected_backup = _safe_backup_path(backup_name)

    current_database = _database_path()

    safety_backup = _create_database_backup(
        prefix="before_restore",
    )

    connections.close_all()

    shutil.copy2(
        selected_backup,
        current_database,
    )

    messages.warning(
        request,
        (
            "Database restore ho gaya hai. Safety backup bhi "
            f"create hua: {safety_backup.name}. "
            "Ab development server stop karke dobara run karein."
        ),
    )

    return redirect("backup_restore")