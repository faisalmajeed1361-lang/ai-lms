from django.contrib import admin

from .models import (
    LearningActivity,
    LearningSubject,
    StudentIdentityCard,
    StudentProfile,
    StudentSubject,
)


# ============================================================
# Student Profile Admin
# ============================================================

@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "student_id",
        "user",
        "guardian_name",
        "date_of_birth",
        "learning_type",
        "profile_level",
        "academic_field",
        "target_exam",
        "preferred_language",
        "daily_study_minutes",
        "updated_at",
    )

    search_fields = (
        "student_id",
        "user__username",
        "user__first_name",
        "user__last_name",
        "guardian_name",
        "institution_name",
        "level_name",
        "department",
        "target_exam",
        "learning_goal",
    )

    list_filter = (
        "learning_type",
        "preferred_language",
        "semester",
        "batch",
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "user",
    )

    readonly_fields = (
        "student_id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Account",
            {
                "fields": (
                    "user",
                    "student_id",
                ),
            },
        ),
        (
            "Student Personal Information",
            {
                "fields": (
                    "guardian_name",
                    "date_of_birth",
                    "admission_date",
                    "section",
                ),
                "description": (
                    "Roll Number Slip aur Student Identity Card ke liye "
                    "guardian name, date of birth aur section yahan save karein."
                ),
            },
        ),
        (
            "Learning Background",
            {
                "fields": (
                    "learning_type",
                    "institution_name",
                    "level_name",
                    "department",
                    "semester",
                    "batch",
                    "cgpa",
                ),
                "description": (
                    "Department aur semester optional hain. "
                    "Institution ka asal naam User account se automatically "
                    "liya jata hai."
                ),
            },
        ),
        (
            "ALI Personalization",
            {
                "fields": (
                    "target_exam",
                    "learning_goal",
                    "preferred_language",
                    "custom_language",
                    "daily_study_minutes",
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
                "classes": (
                    "collapse",
                ),
            },
        ),
    )

    @admin.display(
        description="Guardian Name",
        ordering="guardian_name",
    )
    def guardian_name_display(self, obj):
        return obj.guardian_name or "Not provided"

    @admin.display(
        description="Date of Birth",
        ordering="date_of_birth",
    )
    def date_of_birth_display(self, obj):
        if obj.date_of_birth:
            return obj.date_of_birth.strftime("%d %b %Y")

        return "Not provided"

    @admin.display(
        description="Level",
        ordering="level_name",
    )
    def profile_level(self, obj):
        return obj.level_name or "Not set"

    @admin.display(
        description="Academic Field",
        ordering="department",
    )
    def academic_field(self, obj):
        return obj.department or "Not set"


# ============================================================
# Learning Subject Admin
# ============================================================

@admin.register(LearningSubject)
class LearningSubjectAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "created_by",
        "active_student_count",
        "created_at",
    )

    search_fields = (
        "name",
        "description",
        "created_by__username",
    )

    list_filter = (
        "created_at",
    )

    list_select_related = (
        "created_by",
    )

    readonly_fields = (
        "created_at",
    )

    @admin.display(
        description="Active Students",
    )
    def active_student_count(self, obj):
        return obj.student_learners.filter(
            is_active=True,
        ).count()


# ============================================================
# Student Subject Admin
# ============================================================

@admin.register(StudentSubject)
class StudentSubjectAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "subject",
        "current_level",
        "priority",
        "progress_percentage",
        "weekly_study_minutes",
        "target_date",
        "is_active",
        "updated_at",
    )

    search_fields = (
        "student__student_id",
        "student__user__username",
        "student__user__first_name",
        "student__user__last_name",
        "subject__name",
        "learning_goal",
    )

    list_filter = (
        "current_level",
        "priority",
        "is_active",
        "target_date",
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "student",
        "student__user",
        "subject",
    )

    autocomplete_fields = (
        "student",
        "subject",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Student Subject",
            {
                "fields": (
                    "student",
                    "subject",
                    "current_level",
                    "is_active",
                ),
            },
        ),
        (
            "Personal Learning Plan",
            {
                "fields": (
                    "learning_goal",
                    "weekly_study_minutes",
                    "target_date",
                    "priority",
                    "progress_percentage",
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
                "classes": (
                    "collapse",
                ),
            },
        ),
    )


# ============================================================
# Learning Activity Admin
# ============================================================

@admin.register(LearningActivity)
class LearningActivityAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "student_subject",
        "activity_type",
        "title",
        "duration_minutes",
        "progress_delta",
        "created_at",
    )

    search_fields = (
        "student__student_id",
        "student__user__username",
        "student_subject__subject__name",
        "title",
        "description",
    )

    list_filter = (
        "activity_type",
        "created_at",
    )

    list_select_related = (
        "student",
        "student__user",
        "student_subject",
        "student_subject__subject",
    )

    autocomplete_fields = (
        "student",
        "student_subject",
    )

    readonly_fields = (
        "created_at",
    )

# ============================================================
# Student Identity Card Admin
# ============================================================

@admin.register(StudentIdentityCard)
class StudentIdentityCardAdmin(admin.ModelAdmin):
    list_display = (
        "card_number",
        "student",
        "institution_name",
        "card_status",
        "is_active",
        "issued_at",
        
    )

    search_fields = (
        "card_number",
        "student__student_id",
        "student__user__username",
        "student__user__first_name",
        "student__user__last_name",
        "student__user__institution__name",
        "student__user__institution__code",
    )

    list_filter = (
        "is_active",
        "issued_at",
    )

    list_select_related = (
        "student",
        "student__user",
        "student__user__institution",
        "issued_by",
    )

    readonly_fields = (
        "card_number",
        "verification_token",
        "issued_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Student Identity",
            {
                "fields": (
                    "student",
                    "card_number",
                ),
            },
        ),
        (
            "QR Verification",
            {
                "fields": (
                    "verification_token",
                    "is_active",
                    
                ),
            },
        ),
        (
            "Issuance Record",
            {
                "fields": (
                    "issued_by",
                    "issued_at",
                    "updated_at",
                ),
            },
        ),
    )

    @admin.display(
        description="Institution",
    )
    def institution_name(self, obj):
        institution = obj.student.user.institution

        if institution:
            return institution.name

        return "Not assigned"

    @admin.display(
    description="Card Status",
)
    def card_status(self, obj):
     if obj.is_active:
        return "Active"

     return "Inactive"

    def save_model(
        self,
        request,
        obj,
        form,
        change,
    ):
        if not obj.issued_by_id:
            obj.issued_by = request.user

        super().save_model(
            request,
            obj,
            form,
            change,
        )