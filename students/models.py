from django.conf import settings
from django.db import models
from django.utils import timezone
import uuid

LEARNING_TYPE_CHOICES = (
    ("school", "School"),
    ("college", "College"),
    ("university", "University"),
    ("test_prep", "Test Preparation"),
    ("professional", "Professional"),
    ("self_study", "Self Study"),
    ("other", "Other"),
)


SKILL_LEVEL_CHOICES = (
    ("new", "Just Starting"),
    ("beginner", "Beginner"),
    ("intermediate", "Intermediate"),
    ("advanced", "Advanced"),
)


PREFERRED_LANGUAGE_CHOICES = (
    ("english", "English"),
    ("urdu", "Urdu"),
    ("roman_urdu", "Roman Urdu"),
    ("other", "Other"),
)


# Only used to display readable labels for old database values.
# New students are not restricted to this list.
LEGACY_DEPARTMENT_LABELS = {
    "CS": "Computer Science",
    "SE": "Software Engineering",
    "IT": "Information Technology",
    "AI": "Artificial Intelligence",
    "DS": "Data Science",
    "ML": "Machine Learning",
    "CY": "Cyber Security",
    "CC": "Cloud Computing",
    "CE": "Computer Engineering",
    "CIVIL": "Civil Engineering",
    "ME": "Mechanical Engineering",
    "EE": "Electrical Engineering",
    "ECE": "Electronics Engineering",
    "CHE": "Chemical Engineering",
    "PET": "Petroleum Engineering",
    "AUTO": "Automotive Engineering",
    "AERO": "Aerospace Engineering",
    "IND": "Industrial Engineering",
    "TEXT": "Textile Engineering",
    "BBA": "Business Administration",
    "MBA": "Master of Business Administration",
    "ACC": "Accounting",
    "FIN": "Finance",
    "MKT": "Marketing",
    "HRM": "Human Resource Management",
    "SCM": "Supply Chain Management",
    "MBBS": "MBBS",
    "BDS": "Dental Surgery",
    "PHARM": "Pharmacy",
    "NURS": "Nursing",
    "DPT": "Doctor of Physical Therapy",
    "MLS": "Medical Laboratory Sciences",
    "PHY": "Physics",
    "CHEM": "Chemistry",
    "BIO": "Biotechnology",
    "MATH": "Mathematics",
    "STAT": "Statistics",
    "ENV": "Environmental Science",
    "ENG": "English",
    "URDU": "Urdu",
    "ISL": "Islamic Studies",
    "PSY": "Psychology",
    "SOC": "Sociology",
    "POL": "Political Science",
    "HIST": "History",
    "GEO": "Geography",
    "MEDIA": "Media Studies",
    "EDU": "Education",
    "ECE_EDU": "Early Childhood Education",
    "LAW": "Law",
    "AGR": "Agriculture",
    "HORT": "Horticulture",
    "FOOD": "Food Science",
    "ARCH": "Architecture",
    "FASHION": "Fashion Design",
    "GRAPHICS": "Graphic Design",
    "INT": "Interior Design",
    "TOUR": "Tourism & Hospitality",
}

from django.conf import settings
from django.db import models


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )

    student_id = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
    )

    learning_type = models.CharField(
        max_length=20,
        choices=LEARNING_TYPE_CHOICES,
        default="self_study",
        db_index=True,
    )

    institution_name = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text=(
            "Legacy field. Main institution User model se "
            "automatic li jayegi."
        ),
    )

    guardian_name = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text=(
            "Father, mother ya legal guardian ka naam."
        ),
    )

    date_of_birth = models.DateField(
        null=True,
        blank=True,
    )

    admission_date = models.DateField(
        null=True,
        blank=True,
    )

    section = models.CharField(
        max_length=80,
        blank=True,
        default="",
        help_text=(
            "Example: A, Blue, BSCS-A, Morning ya Section 1."
        ),
    )

    level_name = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text=(
            "Example: Grade 10, First Year, Semester 3 "
            "ya koi custom level."
        ),
    )

    department = models.CharField(
        verbose_name="Academic field / department",
        max_length=150,
        blank=True,
        default="",
        help_text=(
            "School ke liye group, college ke liye program "
            "aur university ke liye department."
        ),
    )

    semester = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    batch = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text=(
            "Example: 2026, Spring 2026 ya FSC 2026."
        ),
    )

    cgpa = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        default=None,
    )

    target_exam = models.CharField(
        max_length=150,
        blank=True,
        default="",
    )

    learning_goal = models.TextField(
        blank=True,
        default="",
    )

    preferred_language = models.CharField(
        max_length=20,
        choices=PREFERRED_LANGUAGE_CHOICES,
        default="english",
    )

    custom_language = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    daily_study_minutes = models.PositiveIntegerField(
        default=60,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "student_id",
        )

        verbose_name = "Student Profile"
        verbose_name_plural = "Student Profiles"

    @property
    def institution(self):
        """
        Student ki actual institution User model se aati hai.
        """
        return getattr(
            self.user,
            "institution",
            None,
        )

    @property
    def current_institution_name(self):
        if self.user.institution_id:
            return self.user.institution.name

        return self.institution_name

    @property
    def display_name(self):
        full_name = self.user.get_full_name().strip()

        if full_name:
            return full_name

        return self.user.username

    @property
    def display_level(self):
        if self.level_name:
            return self.level_name

        if self.semester:
            return f"Semester {self.semester}"

        return self.get_learning_type_display()

    @property
    def display_academic_field(self):
        if not self.department:
            return "General Learning"

        return LEGACY_DEPARTMENT_LABELS.get(
            self.department,
            self.department,
        )

    @property
    def display_language(self):
        if (
            self.preferred_language == "other"
            and self.custom_language
        ):
            return self.custom_language

        return self.get_preferred_language_display()

    def save(self, *args, **kwargs):
        if not self.student_id:
            current_year = timezone.localdate().year
            prefix = f"STU{current_year}"

            existing_ids = (
                StudentProfile.objects
                .filter(
                    student_id__startswith=prefix,
                )
                .values_list(
                    "student_id",
                    flat=True,
                )
            )

            used_numbers = []

            for existing_id in existing_ids:
                number_part = existing_id[len(prefix):]

                if number_part.isdigit():
                    used_numbers.append(
                        int(number_part),
                    )

            next_number = (
                max(used_numbers, default=0) + 1
            )

            candidate_id = (
                f"{prefix}{next_number:03d}"
            )

            while StudentProfile.objects.filter(
                student_id=candidate_id,
            ).exists():
                next_number += 1

                candidate_id = (
                    f"{prefix}{next_number:03d}"
                )

            self.student_id = candidate_id

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.student_id} - "
            f"{self.display_name}"
        )


class StudentIdentityCard(models.Model):
    """
    Campus entry aur student identity verification card.

    Ye exam roll-number slip se bilkul alag hai.
    """

    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="identity_card",
    )

    card_number = models.CharField(
        max_length=80,
        unique=True,
        blank=True,
    )

    verification_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issued_student_identity_cards",
    )

    issued_at = models.DateTimeField(
        auto_now_add=True,
    )

    expires_at = models.DateField(
        null=True,
        blank=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "student__student_id",
        )

        verbose_name = "Student Identity Card"
        verbose_name_plural = "Student Identity Cards"

    @property
    def institution(self):
        return self.student.user.institution

    @property
    def qr_verification_value(self):
        return str(self.verification_token)

    def save(self, *args, **kwargs):
        if not self.card_number:
            institution_code = (
                self.student.user.institution.code
            )

            self.card_number = (
                f"{institution_code}-ID-"
                f"{self.student.student_id}"
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.card_number} - "
            f"{self.student.display_name}"
        )

class LearningSubject(models.Model):
    """
    A subject/topic created dynamically by a student or teacher.
    There is no hard-coded subject list.
    """

    name = models.CharField(
        max_length=200,
        unique=True,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_learning_subjects",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ("name",)

    def save(self, *args, **kwargs):
        self.name = " ".join(
            self.name.split()
        ).strip()

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class StudentSubject(models.Model):
    """
    Connects a student to a self-selected subject and stores
    the information required for personalized ALI guidance.
    """

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="learning_subjects",
    )

    subject = models.ForeignKey(
        LearningSubject,
        on_delete=models.CASCADE,
        related_name="student_learners",
    )

    current_level = models.CharField(
        max_length=20,
        choices=SKILL_LEVEL_CHOICES,
        default="new",
    )

    learning_goal = models.TextField(
        blank=True,
        default="",
    )

    weekly_study_minutes = models.PositiveIntegerField(
        default=300,
    )

    target_date = models.DateField(
        null=True,
        blank=True,
    )

    priority = models.PositiveSmallIntegerField(
        default=3,
        help_text="Priority from 1 (highest) to 5 (lowest).",
    )

    progress_percentage = models.PositiveSmallIntegerField(
        default=0,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "priority",
            "-updated_at",
        )

        constraints = [
            models.UniqueConstraint(
                fields=("student", "subject"),
                name="unique_student_learning_subject",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    priority__gte=1,
                    priority__lte=5,
                ),
                name="student_subject_priority_1_to_5",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    progress_percentage__gte=0,
                    progress_percentage__lte=100,
                ),
                name="student_subject_progress_0_to_100",
            ),
        ]

    def __str__(self):
        return (
            f"{self.student.student_id} - "
            f"{self.subject.name}"
        )


class LearningActivity(models.Model):
    """
    Stores real learning work completed by a student.

    StudentSubject is optional so general ALI chats can also be
    recorded, while subject-based chats update a specific subject.
    """

    ACTIVITY_TYPE_CHOICES = (
        ("ali_chat", "ALI Chat"),
        ("quiz", "Quiz"),
        ("notes", "Notes"),
        ("practice", "Practice"),
        ("topic", "Topic Learning"),
        ("study_session", "Study Session"),
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="learning_activities",
    )

    student_subject = models.ForeignKey(
        StudentSubject,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="activities",
    )

    activity_type = models.CharField(
        max_length=30,
        choices=ACTIVITY_TYPE_CHOICES,
        db_index=True,
    )

    title = models.CharField(
        max_length=255,
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    duration_minutes = models.PositiveIntegerField(
        default=0,
    )

    progress_delta = models.PositiveSmallIntegerField(
        default=0,
        help_text="Progress actually awarded by this activity.",
    )

    metadata = models.JSONField(
        blank=True,
        default=dict,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )

    class Meta:
        ordering = ("-created_at",)

        indexes = [
            models.Index(
                fields=("student", "-created_at"),
                name="learnact_student_date",
            ),
            models.Index(
                fields=("student_subject", "-created_at"),
                name="learnact_subject_date",
            ),
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    progress_delta__gte=0,
                    progress_delta__lte=10,
                ),
                name="learning_activity_delta_0_to_10",
            ),
        ]

    def __str__(self):
        return (
            f"{self.student.student_id} - "
            f"{self.get_activity_type_display()} - "
            f"{self.title}"
        )


