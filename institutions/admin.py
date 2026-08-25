from django.contrib import admin

from .models import Institution


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "institution_type",
        "city",
        "principal_name",
        "is_active",
        "created_at",
    )

    list_filter = (
        "institution_type",
        "is_active",
        "city",
    )

    search_fields = (
        "code",
        "name",
        "city",
        "principal_name",
        "registration_number",
    )

    ordering = (
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "name",
                    "code",
                    "institution_type",
                    "logo",
                    "is_active",
                ),
            },
        ),
        (
            "Contact Information",
            {
                "fields": (
                    "email",
                    "phone",
                    "address",
                    "city",
                ),
            },
        ),
        (
            "Administration",
            {
                "fields": (
                    "principal_name",
                    "registration_number",
                    "established_year",
                    "created_by",
                ),
            },
        ),
        (
            "System Information",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    def save_model(
        self,
        request,
        obj,
        form,
        change,
    ):
        if not obj.created_by_id:
            obj.created_by = request.user

        super().save_model(
            request,
            obj,
            form,
            change,
        )