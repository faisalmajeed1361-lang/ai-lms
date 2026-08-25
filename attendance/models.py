from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from courses.models import Course
from students.models import StudentProfile


class AttendanceSession(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="attendance_sessions",
    )

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="attendance_sessions",
    )

    lecture_number = models.PositiveIntegerField()

    date = models.DateField()

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        unique_together = (
            "course",
            "lecture_number",
        )

        ordering = [
            "course",
            "lecture_number",
        ]

    def clean(self):
        if self.lecture_number < 1:
            raise ValidationError(
                "Lecture number must be at least 1."
            )

        if self.lecture_number > self.course.total_lectures:
            raise ValidationError(
                (
                    f"This course allows only "
                    f"{self.course.total_lectures} lectures."
                )
            )

    def __str__(self):
        return (
            f"{self.course.code} - "
            f"Lecture {self.lecture_number}"
        )


class AttendanceRecord(models.Model):
    STATUS_CHOICES = (
        ("present", "Present"),
        ("absent", "Absent"),
    )

    session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE,
        related_name="records",
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="absent",
    )

    marked_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        unique_together = (
            "session",
            "student",
        )

        ordering = [
            "student__student_id",
        ]

    def __str__(self):
        return (
            f"{self.student.student_id} - "
            f"{self.session.course.code} - "
            f"Lecture {self.session.lecture_number} - "
            f"{self.status}"
        )


class GateAttendance(models.Model):
    """
    Campus / school / college / university gate par
    student identity-card QR scan se entry attendance.

    Ye class lecture attendance se alag record hai.
    """

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="gate_attendances",
    )

    identity_card = models.ForeignKey(
        "students.StudentIdentityCard",
        on_delete=models.PROTECT,
        related_name="gate_attendances",
    )

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.PROTECT,
        related_name="gate_attendances",
    )

    attendance_date = models.DateField(
        default=timezone.localdate,
        db_index=True,
    )

    first_scanned_at = models.DateTimeField(
        default=timezone.now,
    )

    last_scanned_at = models.DateTimeField(
        default=timezone.now,
    )

    scan_count = models.PositiveIntegerField(
        default=1,
    )

    gate_name = models.CharField(
        max_length=120,
        default="Main Gate",
    )

    scanned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scanned_gate_attendances",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "-attendance_date",
            "-last_scanned_at",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "student",
                    "attendance_date",
                ),
                name="one_gate_attendance_per_student_per_day",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.student_id
            and self.institution_id
            and (
                self.student.user.institution_id
                != self.institution_id
            )
        ):
            raise ValidationError(
                {
                    "institution": (
                        "Student aur gate institution "
                        "same honay chahiye."
                    ),
                }
            )

        if (
            self.identity_card_id
            and self.student_id
            and (
                self.identity_card.student_id
                != self.student_id
            )
        ):
            raise ValidationError(
                {
                    "identity_card": (
                        "Identity card selected student "
                        "ka nahi hai."
                    ),
                }
            )

    def save(self, *args, **kwargs):
        if self.student_id and not self.institution_id:
            self.institution = (
                self.student.user.institution
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.student.student_id} - "
            f"{self.attendance_date} - "
            f"{self.gate_name}"
        )