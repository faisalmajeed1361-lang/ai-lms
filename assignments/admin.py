from django.contrib import admin
from .models import Assignment
from .models import Assignment, AssignmentSubmission

@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "submission_id",
        "assignment",
        "student",
        "status",
        "marks",
        "submitted_at",
    )

    search_fields = (
        "submission_id",
        "assignment__title",
        "student__student_id",
        "student__user__username",
    )

    list_filter = (
        "status",
        "assignment",
        "submitted_at",
    )

    readonly_fields = (
        "submission_id",
        "submitted_at",
    )