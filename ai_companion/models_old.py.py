"""
ALI Database Models

Purpose:
Stores ALI conversations and chat messages.
"""

from django.conf import settings
from django.db import models


class Conversation(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ali_conversations",
    )

    title = models.CharField(
        max_length=200,
        default="New Conversation",
    )

    is_pinned = models.BooleanField(
        default=False,
    )

    is_archived = models.BooleanField(
        default=False,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    last_message_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = [
            "-is_pinned",
            "-last_message_at",
        ]

    def __str__(self):
        return self.title


class Message(models.Model):
    """
    Stores one student or ALI message.
    """

    ROLE_CHOICES = (
        ("user", "Student"),
        ("assistant", "ALI"),
    )

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
    )

    content = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.role} - {self.conversation.title}"