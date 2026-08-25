from django.contrib import admin

from .models import Result


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "course",
        "obtained_marks",
        "total_marks",
        "grade",
        "grade_point",
        "published",
    )

    list_filter = (
        "published",
        "grade",
        "course__semester",
    )

    search_fields = (
        "student__student_id",
        "student__user__username",
        "course__code",
        "course__title",
    )

    list_editable = (
        "published",
    )