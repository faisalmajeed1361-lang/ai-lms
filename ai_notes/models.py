from django.conf import settings
from django.db import models


class AINote(models.Model):
    LENGTH_CHOICES = [
        ("short", "Short"),
        ("medium", "Medium"),
        ("detailed", "Detailed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_notes",
    )

    subject = models.CharField(max_length=150)
    topic = models.CharField(max_length=250)

    note_length = models.CharField(
        max_length=20,
        choices=LENGTH_CHOICES,
        default="medium",
    )

    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} - {self.topic}"