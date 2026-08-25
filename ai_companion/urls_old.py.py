"""
ALI AI Companion URL Configuration

Purpose:
Defines routes for the AI Learning Companion.
"""

from django.urls import path

from . import views


app_name = "ai_companion"


urlpatterns = [
    # Main ALI chat page
    path(
        "",
        views.chat_page,
        name="chat",
    ),

    # Receives student messages
    path(
        "send/",
        views.send_message,
        name="send_message",
    ),
]