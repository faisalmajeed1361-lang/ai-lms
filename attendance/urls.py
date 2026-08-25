from django.urls import path

from . import views


urlpatterns = [
    path(
        "take/",
        views.take_attendance,
        name="take_attendance",
    ),
    path(
        "student/",
        views.student_attendance,
        name="student_attendance",
    ),
    path(
        "admin/reports/",
        views.admin_attendance_reports,
        name="admin_attendance_reports",
    ),
    path(
        "gate/",
        views.gate_attendance_scanner,
        name="gate_attendance_scanner",
    ),
    path(
        "gate/scan/",
        views.gate_attendance_scan_api,
        name="gate_attendance_scan_api",
    ),
    path(
        "gate/records/",
        views.gate_attendance_records,
        name="gate_attendance_records",
    ),
]