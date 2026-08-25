from django.conf import settings
from django.db import models


class AIAssignment(models.Model):

    ASSIGNMENT_TYPE_CHOICES = [
        ("short", "Short Questions"),
        ("long", "Long Questions"),
        ("mixed", "Mixed Questions"),
        ("project", "Project Assignment"),
    ]

    DIFFICULTY_CHOICES = [
        ("easy", "Easy"),
        ("medium", "Medium"),
        ("hard", "Hard"),
    ]

    QUESTION_CHOICES = [
        (5, "5"),
        (10, "10"),
        (15, "15"),
        (20, "20"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_assignments",
    )

    subject = models.CharField(
        max_length=200,
    )

    topic = models.CharField(
        max_length=300,
    )

    assignment_type = models.CharField(
        max_length=30,
        choices=ASSIGNMENT_TYPE_CHOICES,
        default="mixed",
    )

    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default="medium",
    )

    number_of_questions = models.PositiveIntegerField(
        choices=QUESTION_CHOICES,
        default=5,
    )

    requirements = models.TextField(
        blank=True,
        default="",
    )

    generated_assignment = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    def __str__(self):
        return f"{self.subject} - {self.topic}"