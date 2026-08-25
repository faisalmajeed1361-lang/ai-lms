from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "username",
        "email",
        "role",
        "institution",
        "is_active",
        "is_staff",
    )

    list_filter = (
        "role",
        "institution",
        "is_active",
        "is_staff",
    )

    search_fields = (
        "username",
        "first_name",
        "last_name",
        "email",
        "phone",
        "institution__name",
        "institution__code",
    )

    ordering = (
        "institution",
        "username",
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            "AI LMS Account Information",
            {
                "fields": (
                    "role",
                    "institution",
                    "phone",
                    "profile_picture",
                ),
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "AI LMS Account Information",
            {
                "fields": (
                    "email",
                    "role",
                    "institution",
                    "phone",
                    "profile_picture",
                ),
            },
        ),
    )