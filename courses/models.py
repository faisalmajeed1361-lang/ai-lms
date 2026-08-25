from django.conf import settings
from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
)
from django.db import models
from django.core.exceptions import ValidationError
from students.models import StudentProfile


# ============================================================
# Course Choices
# ============================================================

# Existing university records ke liye retained.
SEMESTER_CHOICES = (
    ("1", "Semester 1"),
    ("2", "Semester 2"),
    ("3", "Semester 3"),
    ("4", "Semester 4"),
    ("5", "Semester 5"),
    ("6", "Semester 6"),
    ("7", "Semester 7"),
    ("8", "Semester 8"),
)


COURSE_TYPE_CHOICES = (
    ("theory", "Theory"),
    ("lab", "Lab"),
)


LEARNING_TYPE_CHOICES = (
    ("school", "School"),
    ("college", "College"),
    ("university", "University"),
    ("test_prep", "Test Preparation"),
    ("professional", "Professional"),
    ("self_study", "Self Study"),
)


DIFFICULTY_CHOICES = (
    ("beginner", "Beginner"),
    ("intermediate", "Intermediate"),
    ("advanced", "Advanced"),
    ("mixed", "Mixed"),
)


# ============================================================
# Course
# ============================================================

class Course(models.Model):
    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.PROTECT,
        related_name="courses",
    )

    title = models.CharField(
        max_length=200,
    )

    code = models.CharField(
        max_length=20,
    )

    description = models.TextField(
        blank=True,
    )

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={
            "role": "teacher",
        },
        related_name="teaching_courses",
    )

    course_type = models.CharField(
        max_length=10,
        choices=COURSE_TYPE_CHOICES,
        default="theory",
    )

    learning_type = models.CharField(
        max_length=20,
        choices=LEARNING_TYPE_CHOICES,
        default="university",
        db_index=True,
    )

    level_name = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text=(
            "Examples: Grade 10, First Year, Semester 3, "
            "MDCAT Preparation or Beginner."
        ),
    )

    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default="mixed",
    )

    is_self_paced = models.BooleanField(
        default=False,
        help_text=(
            "Enable when students can complete this course "
            "without a fixed class schedule."
        ),
    )

    credits = models.PositiveIntegerField(
        default=3,
        help_text=(
            "Use 0 when credit hours do not apply, such as "
            "test preparation or self-study."
        ),
    )

    semester = models.CharField(
        max_length=2,
        choices=SEMESTER_CHOICES,
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = (
            "institution__name",
            "code",
            "title",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "institution",
                    "code",
                ),
                name=(
                    "unique_course_code_per_institution"
                ),
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.teacher_id
            and self.institution_id
            and self.teacher.institution_id
            != self.institution_id
        ):
            raise ValidationError(
                {
                    "teacher": (
                        "Teacher aur course ka institution "
                        "same hona chahiye."
                    ),
                }
            )

    def save(self, *args, **kwargs):
        self.code = str(
            self.code or ""
        ).strip().upper()

        self.full_clean()

        super().save(*args, **kwargs)

    @property
    def total_lectures(self):
        if self.course_type == "lab":
            return 16

        if self.credits == 3:
            return 32

        if self.credits == 2:
            return 16

        return 16

    @property
    def display_level(self):
        if self.level_name:
            return self.level_name

        if self.semester:
            return f"Semester {self.semester}"

        return self.get_learning_type_display()

    def __str__(self):
        return (
            f"{self.institution.code} - "
            f"{self.code} - {self.title}"
        )

def save(self, *args, **kwargs):
    self.code = str(
        self.code or ""
    ).strip().upper()

    self.full_clean()

    super().save(*args, **kwargs)
    @property
    def total_lectures(self):
        if self.course_type == "lab":
            return 16

        if self.credits == 3:
            return 32

        if self.credits == 2:
            return 16

        return 16

    @property
    def display_level(self):
        if self.level_name:
            return self.level_name

        if self.semester:
            return f"Semester {self.semester}"

        return self.get_learning_type_display()

    def __str__(self):
        return f"{self.code} - {self.title}"


# ============================================================
# Course Module
#
# Example:
# Course: Python Programming
# Module: Python Basics
# ============================================================

class CourseModule(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="modules",
    )

    title = models.CharField(
        max_length=200,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    order = models.PositiveIntegerField(
        default=1,
        help_text=(
            "Module display order inside the course."
        ),
    )

    is_published = models.BooleanField(
        default=False,
        db_index=True,
    )

    available_from = models.DateTimeField(
        null=True,
        blank=True,
        help_text=(
            "Optional date and time when students "
            "can access this module."
        ),
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "order",
            "id",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "course",
                    "title",
                ),
                name="unique_module_title_per_course",
            ),
        ]

    def __str__(self):
        return (
            f"{self.course.code} - "
            f"{self.title}"
        )


# ============================================================
# Course Topic
#
# Example:
# Module: Python Basics
# Topic: Python Loops
# ============================================================

class CourseTopic(models.Model):
    module = models.ForeignKey(
        CourseModule,
        on_delete=models.CASCADE,
        related_name="topics",
    )

    title = models.CharField(
        max_length=200,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    learning_outcomes = models.TextField(
        blank=True,
        default="",
        help_text=(
            "Describe what students should understand "
            "after completing this topic."
        ),
    )

    order = models.PositiveIntegerField(
        default=1,
    )

    estimated_minutes = models.PositiveIntegerField(
        default=30,
        validators=[
            MinValueValidator(1),
        ],
        help_text=(
            "Estimated time required to complete "
            "this topic."
        ),
    )

    is_published = models.BooleanField(
        default=False,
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
            "order",
            "id",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "module",
                    "title",
                ),
                name="unique_topic_title_per_module",
            ),
        ]

    @property
    def course(self):
        return self.module.course

    def __str__(self):
        return (
            f"{self.module.course.code} - "
            f"{self.module.title} - "
            f"{self.title}"
        )


# ============================================================
# Learning Concept
#
# ALI ka main academic foundation.
#
# Har quiz question, assignment, note aur ALI learning
# activity ko concept ke saath connect kiya jayega.
#
# Example:
# Topic: Python Loops
# Concepts:
# - For Loop
# - While Loop
# - Break Statement
# - Continue Statement
# ============================================================

class LearningConcept(models.Model):
    topic = models.ForeignKey(
        CourseTopic,
        on_delete=models.CASCADE,
        related_name="concepts",
    )

    name = models.CharField(
        max_length=200,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    learning_objective = models.TextField(
        blank=True,
        default="",
        help_text=(
            "Describe what the learner must be able "
            "to understand or perform."
        ),
    )

    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default="mixed",
        db_index=True,
    )

    order = models.PositiveIntegerField(
        default=1,
    )

    # ALI concept ko mastered tab samjhega jab student
    # ka calculated score threshold tak pohanch jaye.
    mastery_threshold = models.PositiveIntegerField(
        default=70,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(100),
        ],
        help_text=(
            "Minimum mastery percentage required "
            "for this concept."
        ),
    )

    # Keywords ALI ko uploaded text, questions aur student
    # messages ko correct concept se match karne mein help karenge.
    # Example:
    # ["for loop", "iteration", "range", "while loop"]
    keywords = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "Keywords used by ALI for concept matching. "
            "Enter a JSON list of words or phrases."
        ),
    )

    # Teacher ALI ko concept explain karne ke liye
    # optional instructions de sakta hai.
    ali_instructions = models.TextField(
        blank=True,
        default="",
        help_text=(
            "Optional instructions for how ALI should "
            "teach this concept."
        ),
    )

    is_active = models.BooleanField(
        default=True,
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
            "order",
            "id",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "topic",
                    "name",
                ),
                name="unique_concept_name_per_topic",
            ),
        ]

    @property
    def module(self):
        return self.topic.module

    @property
    def course(self):
        return self.topic.module.course

    def __str__(self):
        return (
            f"{self.topic.module.course.code} - "
            f"{self.topic.title} - "
            f"{self.name}"
        )


# ============================================================
# Student Enrollment
# ============================================================

class Enrollment(models.Model):
    enrollment_id = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="course_enrollments",
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )

    enrolled_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = (
            "-enrolled_at",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "student",
                    "course",
                ),
                name="unique_student_course_enrollment",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.enrollment_id:
            last_enrollment = (
                Enrollment.objects
                .order_by("-id")
                .first()
            )

            next_id = (
                1
                if last_enrollment is None
                else last_enrollment.id + 1
            )

            self.enrollment_id = (
                f"ENR2026{next_id:04d}"
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.enrollment_id} - "
            f"{self.student.student_id} - "
            f"{self.course.code}"
        )