from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from courses.models import Course


MAX_ASSIGNMENT_FILE_SIZE = 3 * 1024 * 1024


def validate_file_size(uploaded_file):
    """
    Student submission file maximum 3 MB honi chahiye.
    """

    if uploaded_file.size > MAX_ASSIGNMENT_FILE_SIZE:
        raise ValidationError(
            "Assignment file size 3 MB se zyada nahi ho sakti."
        )


class Assignment(models.Model):
    """
    Teacher assignment ka topic aur instructions create karega.
    Teacher ko file upload karna zaroori nahi hai.
    """

    assignment_code = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
    )
    assignment_number = models.PositiveIntegerField(
    verbose_name="Assignment Number",
)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="assignments",
    )

    title = models.CharField(
        max_length=200,
    )

    description = models.TextField(
        help_text=(
            "Assignment ka topic aur complete instructions likhein."
        ),
    )

    # Purane assignments ki compatibility ke liye field rakhi hai.
    # Teacher create form mein ye field show nahi hogi.
    attachment = models.FileField(
        upload_to="assignments/",
        validators=[validate_file_size],
        blank=True,
        null=True,
    )

    due_date = models.DateField()

    total_marks = models.PositiveIntegerField(
        default=100,
    )

    allow_resubmission = models.BooleanField(
        default=False,
        verbose_name="Allow Re-Submission",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_assignments",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
     ordering = ("-created_at",)

    constraints = [
        models.UniqueConstraint(
            fields=("course", "assignment_number"),
            name="unique_assignment_number_per_course",
        ),
    ]

    @property
    def is_overdue(self):
        return self.due_date < timezone.localdate()

    def clean(self):
        super().clean()

        if self.total_marks <= 0:
            raise ValidationError(
                {
                    "total_marks": (
                        "Total marks zero se zyada hone chahiye."
                    )
                }
            )

    def save(self, *args, **kwargs):
        if not self.assignment_code:
            latest_assignment = (
                Assignment.objects
                .order_by("-id")
                .first()
            )

            next_number = (
                latest_assignment.id + 1
                if latest_assignment
                else 1
            )

            current_year = timezone.localdate().year

            self.assignment_code = (
                f"ASM{current_year}{next_number:04d}"
            )

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
     return (
        f"Assignment {self.assignment_number} - "
        f"{self.title}"
    )


class AssignmentSubmission(models.Model):
    STATUS_CHOICES = (
        ("submitted", "Submitted"),
        ("checked", "Checked"),
    )

    submission_id = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
    )

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name="submissions",
    )

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.CASCADE,
        related_name="assignment_submissions",
    )

    submission_file = models.FileField(
        upload_to="assignment_submissions/",
        validators=[validate_file_size],
    )

    submitted_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="submitted",
    )

    marks = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
    )

    feedback = models.TextField(
        blank=True,
        default="",
    )

    checked = models.BooleanField(
        default=False,
    )

    class Meta:
        ordering = ("-submitted_at",)

        constraints = [
            models.UniqueConstraint(
                fields=("assignment", "student"),
                name="unique_assignment_student_submission",
            ),
        ]

    def clean(self):
        super().clean()

        if self.marks is not None:
            if self.marks < 0:
                raise ValidationError(
                    {
                        "marks": (
                            "Marks zero se kam nahi ho sakte."
                        )
                    }
                )

            if self.marks > self.assignment.total_marks:
                raise ValidationError(
                    {
                        "marks": (
                            "Marks assignment ke total marks "
                            "se zyada nahi ho sakte."
                        )
                    }
                )

    def save(self, *args, **kwargs):
        if not self.submission_id:
            latest_submission = (
                AssignmentSubmission.objects
                .order_by("-id")
                .first()
            )

            next_number = (
                latest_submission.id + 1
                if latest_submission
                else 1
            )

            current_year = timezone.localdate().year

            self.submission_id = (
                f"SUB{current_year}{next_number:04d}"
            )

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.submission_id} - "
            f"{self.student.student_id}"
        )