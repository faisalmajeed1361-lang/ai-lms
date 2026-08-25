from django.contrib import admin

from .models import (
    Exam,
    ExamAttendance,
    ExamAuditLog,
    ExamInvigilationDuty,
    ExamMark,
    ExamRollNumberSlip,
    ExamSubject,
    GradePolicy,
    GradeRule,
    RecheckingRequest,
)


@admin.register(GradePolicy)
class GradePolicyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "institution",
        "department",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "institution",
    )

    search_fields = (
        "name",
        "department",
        "institution__name",
        "institution__code",
    )

    list_select_related = (
        "institution",
    )


@admin.register(GradeRule)
class GradeRuleAdmin(admin.ModelAdmin):
    list_display = (
        "policy",
        "grade",
        "minimum_percentage",
        "grade_point",
    )

    list_filter = (
        "policy__institution",
    )

    search_fields = (
        "policy__name",
        "grade",
    )

    list_select_related = (
        "policy",
        "policy__institution",
    )


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "institution",
        "exam_type",
        "academic_session",
        "semester",
        "grade_policy",
        "status",
        "start_date",
        "end_date",
    )

    list_filter = (
        "institution",
        "exam_type",
        "status",
        "academic_session",
        "semester",
    )

    search_fields = (
        "title",
        "institution__name",
        "institution__code",
        "academic_session",
    )

    list_select_related = (
        "institution",
        "grade_policy",
        "created_by",
    )


@admin.register(ExamSubject)
class ExamSubjectAdmin(admin.ModelAdmin):
    list_display = (
        "exam",
        "course",
        "exam_date",
        "start_time",
        "end_time",
        "room",
        "theory_max_marks",
        "practical_max_marks",
        "passing_marks",
        "marks_locked",
        "marks_approved",
        "results_published",
    )

    list_filter = (
        "exam__institution",
        "exam",
        "exam_date",
        "marks_locked",
        "marks_approved",
        "results_published",
    )

    search_fields = (
        "exam__title",
        "course__code",
        "course__title",
        "room",
    )

    list_select_related = (
        "exam",
        "exam__institution",
        "course",
        "approved_by",
        "published_by",
    )


@admin.register(ExamMark)
class ExamMarkAdmin(admin.ModelAdmin):
    list_display = (
        "exam_subject",
        "student",
        "theory_marks",
        "practical_marks",
        "total_obtained_marks",
        "percentage",
        "is_absent",
        "is_passed",
        "entered_by",
        "updated_at",
    )

    list_filter = (
        "is_absent",
        "exam_subject__exam",
        "exam_subject__course",
    )

    search_fields = (
        "student__student_id",
        "student__user__username",
        "exam_subject__course__code",
        "exam_subject__exam__title",
    )

    list_select_related = (
        "exam_subject",
        "exam_subject__exam",
        "exam_subject__course",
        "student",
        "student__user",
        "entered_by",
    )


@admin.register(ExamAttendance)
class ExamAttendanceAdmin(admin.ModelAdmin):
    list_display = (
        "exam_subject",
        "student",
        "status",
        "marked_by",
        "marked_at",
    )

    list_filter = (
        "status",
        "exam_subject__exam",
        "exam_subject__course",
    )

    search_fields = (
        "student__student_id",
        "student__user__username",
        "exam_subject__course__code",
    )

    list_select_related = (
        "exam_subject",
        "exam_subject__exam",
        "exam_subject__course",
        "student",
        "student__user",
        "marked_by",
    )


@admin.register(ExamRollNumberSlip)
class ExamRollNumberSlipAdmin(admin.ModelAdmin):
    list_display = (
        "exam",
        "student",
        "roll_number",
        "is_active",
        "issued_by",
        "issued_at",
    )

    list_filter = (
        "is_active",
        "exam",
    )

    search_fields = (
        "roll_number",
        "student__student_id",
        "student__user__username",
        "exam__title",
    )

    list_select_related = (
        "exam",
        "student",
        "student__user",
        "issued_by",
    )


@admin.register(RecheckingRequest)
class RecheckingRequestAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "exam_mark",
        "status",
        "reviewed_by",
        "reviewed_at",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "student__student_id",
        "student__user__username",
        "exam_mark__exam_subject__course__code",
    )

    list_select_related = (
        "student",
        "student__user",
        "exam_mark",
        "exam_mark__exam_subject",
        "exam_mark__exam_subject__course",
        "reviewed_by",
    )


@admin.register(ExamInvigilationDuty)
class ExamInvigilationDutyAdmin(admin.ModelAdmin):
    list_display = (
        "exam_subject",
        "invigilator",
        "duty_role",
        "room",
        "reporting_time",
        "is_active",
        "assigned_by",
        "assigned_at",
    )

    list_filter = (
        "duty_role",
        "is_active",
        "exam_subject__exam",
        "exam_subject__exam_date",
    )

    search_fields = (
        "exam_subject__exam__title",
        "exam_subject__course__code",
        "invigilator__username",
        "invigilator__first_name",
        "invigilator__last_name",
        "room",
    )

    list_select_related = (
        "exam_subject",
        "exam_subject__exam",
        "exam_subject__course",
        "invigilator",
        "assigned_by",
    )


@admin.register(ExamAuditLog)
class ExamAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "action",
        "exam",
        "exam_subject",
        "actor",
    )

    list_filter = (
        "action",
        "exam",
        "created_at",
    )

    search_fields = (
        "exam__title",
        "exam_subject__course__code",
        "exam_subject__course__title",
        "actor__username",
        "actor__first_name",
        "actor__last_name",
    )

    list_select_related = (
        "exam",
        "exam_subject",
        "exam_subject__course",
        "actor",
    )

    readonly_fields = (
        "exam",
        "exam_subject",
        "actor",
        "action",
        "details",
        "created_at",
    )

    def has_add_permission(
        self,
        request,
    ):
        return False

    def has_change_permission(
        self,
        request,
        obj=None,
    ):
        return False

    def has_delete_permission(
        self,
        request,
        obj=None,
    ):
        return False