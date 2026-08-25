from django.conf import settings
from django.db import models
from django.utils import timezone

from courses.models import (
    Course,
    LearningConcept,
)


# ============================================================
# Quiz
# ============================================================

class Quiz(models.Model):
    STATUS_CHOICES = (
        ("draft", "Draft"),
        ("published", "Published"),
    )

    title = models.CharField(
        max_length=200,
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="quizzes",
    )

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_quizzes",
    )

    duration_minutes = models.PositiveIntegerField(
        default=10,
        help_text="Quiz duration in minutes.",
    )

    total_marks = models.PositiveIntegerField(
        default=10,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        db_index=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "-created_at",
        )

    @property
    def is_published(self):
        return self.status == "published"

    @property
    def question_count(self):
        return self.questions.count()

    def __str__(self):
        return (
            f"{self.title} - "
            f"{self.course.code}"
        )


# ============================================================
# Quiz Question
#
# Supports both objective and subjective questions.
# Every question can also be mapped to an ALI concept.
# ============================================================

class QuizQuestion(models.Model):
    QUESTION_TYPE_CHOICES = (
        ("mcq", "Multiple Choice Question"),
        ("true_false", "True / False"),
        ("short_answer", "Short Answer"),
        ("long_answer", "Long / Theory Answer"),
        ("numerical", "Numerical Question"),
        ("file_upload", "File Upload Answer"),
    )

    ANSWER_CHOICES = (
        ("A", "Option A"),
        ("B", "Option B"),
        ("C", "Option C"),
        ("D", "Option D"),
    )

    DIFFICULTY_CHOICES = (
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
        ("mixed", "Mixed"),
    )

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name="questions",
    )

    # ========================================================
    # Question type
    # ========================================================

    question_type = models.CharField(
        max_length=30,
        choices=QUESTION_TYPE_CHOICES,
        default="mcq",
        db_index=True,
    )

    # ========================================================
    # ALI concept mapping
    # ========================================================

    concept = models.ForeignKey(
        LearningConcept,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quiz_questions",
        help_text=(
            "Select the learning concept evaluated "
            "by this question."
        ),
    )

    question = models.TextField()

    # ========================================================
    # MCQ options
    #
    # These fields are optional because theory questions
    # do not require A, B, C and D options.
    # ========================================================

    option_a = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    option_b = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    option_c = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    option_d = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    correct_answer = models.CharField(
        max_length=1,
        choices=ANSWER_CHOICES,
        blank=True,
        default="",
        help_text=(
            "Required for MCQ or True/False questions."
        ),
    )

    # ========================================================
    # Subjective answer settings
    # ========================================================

    model_answer = models.TextField(
        blank=True,
        default="",
        help_text=(
            "Teacher's expected answer. ALI may use it "
            "as a reference while evaluating the response."
        ),
    )

    grading_rubric = models.TextField(
        blank=True,
        default="",
        help_text=(
            "Marking criteria for short, long, numerical "
            "or uploaded answers."
        ),
    )

    marks = models.PositiveIntegerField(
        default=1,
    )

    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default="mixed",
        db_index=True,
    )

    answer_explanation = models.TextField(
        blank=True,
        default="",
        help_text=(
            "Explanation shown after submission or used "
            "by ALI while teaching this concept."
        ),
    )

    is_ai_generated = models.BooleanField(
        default=False,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "id",
        )

    @property
    def course(self):
        return self.quiz.course

    @property
    def requires_options(self):
        return self.question_type in {
            "mcq",
            "true_false",
        }

    @property
    def requires_manual_grading(self):
        return self.question_type in {
            "short_answer",
            "long_answer",
            "numerical",
            "file_upload",
        }

    def __str__(self):
        return self.question


# ============================================================
# Quiz Attempt
# ============================================================

class QuizAttempt(models.Model):
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name="attempts",
    )

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
    )

    started_at = models.DateTimeField(
        default=timezone.now,
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    score = models.PositiveIntegerField(
        default=0,
    )

    total_marks = models.PositiveIntegerField(
        default=0,
    )

    is_submitted = models.BooleanField(
        default=False,
        db_index=True,
    )

    # Subjective questions teacher se check hone hon
    # to attempt pending grading mein rahega.
    requires_manual_grading = models.BooleanField(
        default=False,
    )

    is_fully_graded = models.BooleanField(
        default=False,
    )

    class Meta:
        ordering = (
            "-started_at",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "quiz",
                    "student",
                ),
                name="unique_student_quiz_attempt",
            ),
        ]

    @property
    def percentage(self):
        if not self.total_marks:
            return 0

        return round(
            (
                float(self.score)
                / float(self.total_marks)
            ) * 100,
            2,
        )

    def __str__(self):
        return (
            f"{self.student.username} - "
            f"{self.quiz.title}"
        )


# ============================================================
# Student Answer
#
# Supports MCQ answers and written/theory answers.
# ============================================================

class StudentAnswer(models.Model):
    ANSWER_CHOICES = (
        ("A", "Option A"),
        ("B", "Option B"),
        ("C", "Option C"),
        ("D", "Option D"),
    )

    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name="answers",
    )

    question = models.ForeignKey(
        QuizQuestion,
        on_delete=models.CASCADE,
        related_name="student_answers",
    )

    # Used for MCQ and True/False answers.
    selected_answer = models.CharField(
        max_length=1,
        choices=ANSWER_CHOICES,
        blank=True,
        default="",
    )

    # Used for short, long and numerical answers.
    written_answer = models.TextField(
        blank=True,
        default="",
    )

    # Used for file-upload questions.
    uploaded_answer = models.FileField(
        upload_to="quiz_answers/%Y/%m/",
        null=True,
        blank=True,
    )

    is_correct = models.BooleanField(
        default=False,
    )

    marks_awarded = models.PositiveIntegerField(
        default=0,
    )

    # ALI may suggest marks, but teacher will approve
    # marks for subjective questions.
    ali_suggested_marks = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )

    ali_feedback = models.TextField(
        blank=True,
        default="",
    )

    teacher_feedback = models.TextField(
        blank=True,
        default="",
    )

    is_graded = models.BooleanField(
        default=False,
    )

    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="graded_quiz_answers",
    )

    graded_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "question__id",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "attempt",
                    "question",
                ),
                name="unique_attempt_question_answer",
            ),
        ]

    @property
    def concept(self):
        return self.question.concept

    def __str__(self):
        return (
            f"{self.attempt.student.username} - "
            f"Question {self.question.id}"
        )