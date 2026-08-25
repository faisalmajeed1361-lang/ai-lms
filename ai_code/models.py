from django.conf import settings
from django.db import models


class AICode(models.Model):

    LANGUAGE_CHOICES = [
        ("python", "Python"),
        ("javascript", "JavaScript"),
        ("java", "Java"),
        ("cpp", "C++"),
        ("csharp", "C#"),
        ("dart", "Dart"),
        ("html_css", "HTML / CSS"),
        ("sql", "SQL"),
    ]

    MODE_CHOICES = [
        ("generate", "Generate Code"),
        ("explain", "Explain Code"),
        ("debug", "Debug Code"),
        ("optimize", "Optimize Code"),
        ("convert", "Convert Code"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_codes",
    )

    title = models.CharField(max_length=200)

    programming_language = models.CharField(
        max_length=30,
        choices=LANGUAGE_CHOICES,
        default="python",
    )

    mode = models.CharField(
        max_length=20,
        choices=MODE_CHOICES,
        default="generate",
    )

    prompt = models.TextField()
    generated_code = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.programming_language}"