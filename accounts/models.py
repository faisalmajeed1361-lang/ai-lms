from django.contrib.auth.models import AbstractUser
from django.db import models


ROLE_CHOICES = (
    ("student", "Student"),
    ("teacher", "Teacher"),
    ("admin", "Admin"),
)


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="student",
        db_index=True,
    )

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.PROTECT,
        related_name="users",
        help_text=(
            "School, college or university to which "
            "this user belongs."
        ),
    )

    phone = models.CharField(
        max_length=15,
        blank=True,
    )

    profile_picture = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True,
    )

    @property
    def institution_name(self):
        if self.institution:
            return self.institution.name

        return ""

    def __str__(self):
        institution_code = (
            self.institution.code
            if self.institution
            else "NO-INSTITUTION"
        )

        return (
            f"{self.username} "
            f"({self.role} - {institution_code})"
        )