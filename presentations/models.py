from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

from courses.models import Course


def validate_file_size(file):
    max_size = 3 * 1024 * 1024

    if file.size > max_size:
        raise ValidationError(
            "File size must not exceed 3 MB."
        )


def presentation_upload_path(instance, filename):
    extension = Path(filename).suffix.lower()

    safe_name = (
        instance.title
        .strip()
        .replace(" ", "_")
    )

    return (
        f"presentations/"
        f"course_{instance.course_id}/"
        f"{safe_name}{extension}"
    )


class Presentation(models.Model):
    STATUS_CHOICES = (
        ("draft", "Draft"),
        ("published", "Published"),
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="presentations"
    )

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_presentations"
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField(
        blank=True
    )

    attachment = models.FileField(
    upload_to=presentation_upload_path,
    validators=[
        validate_file_size,
        FileExtensionValidator(
            allowed_extensions=[
                "pdf",
                "ppt",
                "pptx",
            ]
        ),
    ],
    blank=True,
    null=True,
)

    total_marks = models.PositiveIntegerField(
        default=10
    )

    due_date = models.DateTimeField()

    extended_due_date = models.DateTimeField(
        null=True,
        blank=True
    )

    allow_late_submission = models.BooleanField(
        default=False
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]

    @property
    def effective_due_date(self):
        return self.extended_due_date or self.due_date

    @property
    def is_expired(self):
        return timezone.now() > self.effective_due_date

    def clean(self):
        if self.total_marks < 1:
            raise ValidationError({
                "total_marks": "Total marks must be at least 1."
            })

        if (
            self.extended_due_date
            and self.due_date
            and self.extended_due_date <= self.due_date
        ):
            raise ValidationError({
                "extended_due_date": (
                    "Extended due date must be later "
                    "than the original due date."
                )
            })

    def __str__(self):
        return (
            f"{self.title} - "
            f"{self.course.code}"
        )
    
class PresentationSubmission(models.Model):

    presentation = models.ForeignKey(
        Presentation,
        on_delete=models.CASCADE,
        related_name="submissions"
    )

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    file = models.FileField(
        upload_to="presentation_submissions/",
        validators=[
            validate_file_size,
            FileExtensionValidator(
                allowed_extensions=[
                    "pdf",
                    "ppt",
                    "pptx"
                ]
            ),
        ]
    )

    submitted_at = models.DateTimeField(
        auto_now_add=True
    )

    marks = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    remarks = models.TextField(
        blank=True
    )

    class Meta:
        unique_together = (
            "presentation",
            "student",
        )

    @property
    def is_late(self):
        return (
            self.submitted_at >
            self.presentation.effective_due_date
        )

    def __str__(self):
        return (
            f"{self.student.username} - "
            f"{self.presentation.title}"
        )