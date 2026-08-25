from django.contrib import admin

from .models import (
    Quiz,
    QuizAttempt,
    QuizQuestion,
    StudentAnswer,
)


class QuizQuestionInline(admin.TabularInline):
    model = QuizQuestion
    extra = 0

    fields = (
        "question",
        "option_a",
        "option_b",
        "option_c",
        "option_d",
        "correct_answer",
        "marks",
    )


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "course",
        "teacher",
        "duration_minutes",
        "total_marks",
        "question_count",
        "status",
        "created_at",
    )

    search_fields = (
        "title",
        "course__title",
        "course__code",
        "teacher__username",
    )

    list_filter = (
        "status",
        "course",
        "created_at",
    )

    list_select_related = (
        "course",
        "teacher",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    inlines = (
        QuizQuestionInline,
    )

    actions = (
        "publish_selected_quizzes",
        "move_selected_to_draft",
    )

    @admin.display(description="Questions")
    def question_count(self, obj):
        return obj.questions.count()

    @admin.action(description="Publish selected quizzes")
    def publish_selected_quizzes(
        self,
        request,
        queryset,
    ):
        updated = queryset.update(
            status="published"
        )

        self.message_user(
            request,
            f"{updated} quiz(es) published.",
        )

    @admin.action(description="Move selected quizzes to draft")
    def move_selected_to_draft(
        self,
        request,
        queryset,
    ):
        updated = queryset.update(
            status="draft"
        )

        self.message_user(
            request,
            f"{updated} quiz(es) moved to draft.",
        )


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = (
        "short_question",
        "quiz",
        "correct_answer",
        "marks",
        "created_at",
    )

    search_fields = (
        "question",
        "quiz__title",
    )

    list_filter = (
        "correct_answer",
        "quiz",
        "created_at",
    )

    list_select_related = ("quiz",)

    @admin.display(description="Question")
    def short_question(self, obj):
        if len(obj.question) > 70:
            return obj.question[:67] + "..."

        return obj.question


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "quiz",
        "score",
        "total_marks",
        "is_submitted",
        "started_at",
        "submitted_at",
    )

    search_fields = (
        "student__username",
        "student__first_name",
        "student__last_name",
        "quiz__title",
    )

    list_filter = (
        "is_submitted",
        "quiz",
        "started_at",
        "submitted_at",
    )

    list_select_related = (
        "student",
        "quiz",
    )

    readonly_fields = (
        "started_at",
        "submitted_at",
    )


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = (
        "attempt",
        "question",
        "selected_answer",
        "is_correct",
        "marks_awarded",
    )

    search_fields = (
        "attempt__student__username",
        "question__question",
    )

    list_filter = (
        "is_correct",
        "selected_answer",
    )

    list_select_related = (
        "attempt",
        "attempt__student",
        "question",
    )