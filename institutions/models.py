from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models


class Institution(models.Model):
    INSTITUTION_TYPE_CHOICES = (
        ("school", "School"),
        ("college", "College"),
        ("university", "University"),
        ("academy", "Academy / Institute"),
    )

    name = models.CharField(
        max_length=255,
    )

    code = models.CharField(
        max_length=30,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[A-Z0-9_-]+$",
                message=(
                    "Code mein sirf capital letters, numbers, "
                    "underscore aur hyphen use karein."
                ),
            ),
        ],
        help_text="Example: APS-KPR, GCUF or AI-COLLEGE",
    )

    institution_type = models.CharField(
        max_length=20,
        choices=INSTITUTION_TYPE_CHOICES,
        db_index=True,
    )

    email = models.EmailField(
        blank=True,
        default="",
    )

    phone = models.CharField(
        max_length=30,
        blank=True,
        default="",
    )

    address = models.TextField(
        blank=True,
        default="",
    )

    city = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    logo = models.ImageField(
        upload_to="institutions/logos/",
        blank=True,
        null=True,
    )

    principal_name = models.CharField(
        verbose_name="Principal / Head / Vice Chancellor",
        max_length=200,
        blank=True,
        default="",
    )

    registration_number = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    established_year = models.PositiveIntegerField(
        null=True,
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_institutions",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "name",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "name",
                    "city",
                ),
                name="unique_institution_name_per_city",
            ),
        ]

    def save(self, *args, **kwargs):
        self.name = " ".join(
            str(self.name or "").split()
        ).strip()

        self.code = (
            str(self.code or "")
            .strip()
            .upper()
        )

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.code} - {self.name} "
            f"({self.get_institution_type_display()})"
        )