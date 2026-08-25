from django.core.exceptions import ValidationError
from django.db import models

from courses.models import Course
from students.models import StudentProfile


class Result(models.Model):
    GRADE_CHOICES = (
        ("A", "A"),
        ("A-", "A-"),
        ("B+", "B+"),
        ("B", "B"),
        ("B-", "B-"),
        ("C+", "C+"),
        ("C", "C"),
        ("D", "D"),
        ("F", "F"),
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="results"
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="results"
    )

    total_marks = models.PositiveIntegerField(
        default=100
    )

    obtained_marks = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    grade = models.CharField(
        max_length=2,
        choices=GRADE_CHOICES,
        blank=True
    )

    grade_point = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )

    published = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "student",
                    "course",
                ],
                name="unique_student_course_result"
            )
        ]

        ordering = [
            "course__semester",
            "course__code",
        ]

    @property
    def percentage(self):
        if not self.total_marks:
            return 0

        return round(
            (
                float(self.obtained_marks)
                / float(self.total_marks)
            ) * 100,
            2
        )

    @property
    def is_passed(self):
        return self.percentage >= 50

    @property
    def result_status(self):
        return "Pass" if self.is_passed else "Fail"

    def calculate_grade_and_point(self):
        percentage = self.percentage

        if percentage >= 85:
            return "A", 4.00
        elif percentage >= 80:
            return "A-", 3.70
        elif percentage >= 75:
            return "B+", 3.30
        elif percentage >= 70:
            return "B", 3.00
        elif percentage >= 65:
            return "B-", 2.70
        elif percentage >= 60:
            return "C+", 2.30
        elif percentage >= 55:
            return "C", 2.00
        elif percentage >= 50:
            return "D", 1.00

        return "F", 0.00

    def clean(self):
        if self.total_marks <= 0:
            raise ValidationError({
                "total_marks": (
                    "Total marks must be greater than zero."
                )
            })

        if self.obtained_marks < 0:
            raise ValidationError({
                "obtained_marks": (
                    "Obtained marks cannot be negative."
                )
            })

        if self.obtained_marks > self.total_marks:
            raise ValidationError({
                "obtained_marks": (
                    "Obtained marks cannot exceed total marks."
                )
            })

    def save(self, *args, **kwargs):
        self.full_clean()

        self.grade, self.grade_point = (
            self.calculate_grade_and_point()
        )

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.student.student_id} - "
            f"{self.course.code} - "
            f"{self.grade}"
        )