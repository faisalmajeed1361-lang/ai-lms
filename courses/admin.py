from django.contrib import admin

from .models import (
    Course,
    CourseModule,
    CourseTopic,
    Enrollment,
    LearningConcept,
)


# ============================================================
# Course Module Inline
#
# Course edit page par basic modules add/show honge.
# Detailed management separate Module page se hogi.
# ============================================================

class CourseModuleInline(admin.TabularInline):
    model = CourseModule

    fields = (
        "title",
        "order",
        "is_published",
        "available_from",
    )

    extra = 0

    show_change_link = True

    ordering = (
        "order",
        "id",
    )


# ============================================================
# Course Admin
# ============================================================

# ============================================================
# Course Admin
# ============================================================

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "title",
        "teacher",
        "learning_type",
        "course_level",
        "difficulty",
        "course_type",
        "institution",
        "is_self_paced",
        "module_count",
        "enrolled_student_count",
        "created_at",
    )

    search_fields = (
        "code",
        "title",
        "description",
        "institution",
        "teacher__username",
        "teacher__first_name",
        "teacher__last_name",
        "level_name",
    )

    list_filter = (
        "learning_type",
        "difficulty",
        "course_type",
        "is_self_paced",
        "semester",
        "credits",
        "created_at",
    )

    list_select_related = (
        "teacher",
    )

    ordering = (
        "code",
        "title",
    )

    inlines = (
        CourseModuleInline,
    )

    fieldsets = (
        (
            "Course Information",
            {
                "fields": (
                    "title",
                    "code",
                    "description",

                    # Institution ab admin form mein show hogi.
                    "institution",

                    "teacher",
                ),
            },
        ),
        (
            "Learning Audience",
            {
                "fields": (
                    "learning_type",
                    "level_name",
                    "difficulty",
                ),
                "description": (
                    "Examples shown in help text are only "
                    "guidance. No subject or level is fixed."
                ),
            },
        ),
        (
            "Course Structure",
            {
                "fields": (
                    "course_type",
                    "credits",
                    "semester",
                    "is_self_paced",
                ),
            },
        ),
    )

    @admin.display(
        description="Level",
        ordering="level_name",
    )
    def course_level(self, obj):
        return obj.display_level

    @admin.display(
        description="Modules",
    )
    def module_count(self, obj):
        return obj.modules.count()

    @admin.display(
        description="Students",
    )
    def enrolled_student_count(self, obj):
        return obj.enrollments.count()


# ============================================================
# Course Topic Inline
#
# Module edit page par topics add/show honge.
# ============================================================

class CourseTopicInline(admin.TabularInline):
    model = CourseTopic

    fields = (
        "title",
        "order",
        "estimated_minutes",
        "is_published",
    )

    extra = 0

    show_change_link = True

    ordering = (
        "order",
        "id",
    )


# ============================================================
# Course Module Admin
# ============================================================

@admin.register(CourseModule)
class CourseModuleAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "course",
        "order",
        "topic_count",
        "is_published",
        "available_from",
        "updated_at",
    )

    search_fields = (
        "title",
        "description",
        "course__code",
        "course__title",
    )

    list_filter = (
        "is_published",
        "course",
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "course",
    )

    autocomplete_fields = (
        "course",
    )

    ordering = (
        "course__code",
        "order",
        "id",
    )

    inlines = (
        CourseTopicInline,
    )

    fieldsets = (
        (
            "Module Information",
            {
                "fields": (
                    "course",
                    "title",
                    "description",
                    "order",
                ),
            },
        ),
        (
            "Publishing",
            {
                "fields": (
                    "is_published",
                    "available_from",
                ),
            },
        ),
    )

    @admin.display(
        description="Topics",
    )
    def topic_count(self, obj):
        return obj.topics.count()


# ============================================================
# Learning Concept Inline
#
# Topic edit page par ALI concepts add/show honge.
# ============================================================

class LearningConceptInline(admin.StackedInline):
    model = LearningConcept

    fields = (
        "name",
        "description",
        "learning_objective",
        "difficulty",
        "order",
        "mastery_threshold",
        "keywords",
        "ali_instructions",
        "is_active",
    )

    extra = 0

    show_change_link = True

    ordering = (
        "order",
        "id",
    )


# ============================================================
# Course Topic Admin
# ============================================================

@admin.register(CourseTopic)
class CourseTopicAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "module",
        "course_name",
        "order",
        "estimated_minutes",
        "concept_count",
        "is_published",
        "updated_at",
    )

    search_fields = (
        "title",
        "description",
        "learning_outcomes",
        "module__title",
        "module__course__code",
        "module__course__title",
    )

    list_filter = (
        "is_published",
        "module__course",
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "module",
        "module__course",
    )

    autocomplete_fields = (
        "module",
    )

    ordering = (
        "module__course__code",
        "module__order",
        "order",
        "id",
    )

    inlines = (
        LearningConceptInline,
    )

    fieldsets = (
        (
            "Topic Information",
            {
                "fields": (
                    "module",
                    "title",
                    "description",
                    "learning_outcomes",
                ),
            },
        ),
        (
            "Learning Settings",
            {
                "fields": (
                    "order",
                    "estimated_minutes",
                    "is_published",
                ),
            },
        ),
    )

    @admin.display(
        description="Course",
        ordering="module__course__code",
    )
    def course_name(self, obj):
        return obj.module.course.code

    @admin.display(
        description="Concepts",
    )
    def concept_count(self, obj):
        return obj.concepts.count()


# ============================================================
# Learning Concept Admin
#
# Ye ALI ka main knowledge structure hai.
# ============================================================

@admin.register(LearningConcept)
class LearningConceptAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "topic",
        "course_name",
        "difficulty",
        "mastery_threshold",
        "order",
        "is_active",
        "updated_at",
    )

    search_fields = (
        "name",
        "description",
        "learning_objective",
        "topic__title",
        "topic__module__title",
        "topic__module__course__code",
        "topic__module__course__title",
    )

    list_filter = (
        "difficulty",
        "is_active",
        "topic__module__course",
        "created_at",
        "updated_at",
    )

    list_select_related = (
        "topic",
        "topic__module",
        "topic__module__course",
    )

    autocomplete_fields = (
        "topic",
    )

    ordering = (
        "topic__module__course__code",
        "topic__module__order",
        "topic__order",
        "order",
        "id",
    )

    fieldsets = (
        (
            "Concept Information",
            {
                "fields": (
                    "topic",
                    "name",
                    "description",
                    "learning_objective",
                    "difficulty",
                    "order",
                    "is_active",
                ),
            },
        ),
        (
            "ALI Intelligence Settings",
            {
                "fields": (
                    "mastery_threshold",
                    "keywords",
                    "ali_instructions",
                ),
                "description": (
                    "These settings help ALI identify, teach "
                    "and evaluate this concept."
                ),
            },
        ),
    )

    @admin.display(
        description="Course",
        ordering="topic__module__course__code",
    )
    def course_name(self, obj):
        return obj.topic.module.course.code


# ============================================================
# Enrollment Admin
# ============================================================

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = (
        "enrollment_id",
        "student",
        "course",
        "course_teacher",
        "enrolled_at",
    )

    search_fields = (
        "enrollment_id",
        "student__student_id",
        "student__user__username",
        "student__user__first_name",
        "student__user__last_name",
        "course__code",
        "course__title",
    )

    list_filter = (
        "course",
        "course__learning_type",
        "enrolled_at",
    )

    list_select_related = (
        "student",
        "student__user",
        "course",
        "course__teacher",
    )

    autocomplete_fields = (
        "student",
        "course",
    )

    readonly_fields = (
        "enrollment_id",
        "enrolled_at",
    )

    @admin.display(
        description="Teacher",
        ordering="course__teacher__username",
    )
    def course_teacher(self, obj):
        if obj.course.teacher:
            return obj.course.teacher.username

        return "Not Assigned"