"""
ALI Views

Purpose:
Displays the chat page, receives student messages,
saves conversations and messages, and returns ALI responses.
"""

import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .models import Conversation, Message

from .services.openrouter import (
    OpenRouterError,
    generate_ali_response,
)

from .services.prompts import (
    build_ali_system_prompt,
)


def get_student_name(request) -> str:
    """
    Return student's first name or username.
    """

    return (
        request.user.first_name
        or request.user.username
        or "Student"
    )


def generate_conversation_title(message: str) -> str:
    """
    Create a short conversation title
    from the student's first message.
    """

    clean_message = " ".join(message.split())

    if len(clean_message) <= 45:
        return clean_message

    return clean_message[:45].rstrip() + "..."


@login_required
def chat_page(request):
    """
    Display ALI chat page.
    """

    conversations = Conversation.objects.filter(
        student=request.user
    ).order_by("-updated_at")[:20]

    context = {
        "student_name": get_student_name(request),
        "conversations": conversations,
    }

    return render(
        request,
        "ai_companion/chat.html",
        context,
    )


@login_required
@require_POST
def send_message(request):
    """
    Receive a student message,
    save it in database,
    generate ALI response,
    save ALI response,
    and return JSON response.
    """

    try:
        body = json.loads(
            request.body.decode("utf-8")
        )

    except (
        json.JSONDecodeError,
        UnicodeDecodeError,
    ):

        return JsonResponse(
            {
                "success": False,
                "error": "Invalid request data.",
            },
            status=400,
        )

    message_text = str(
        body.get("message", "")
    ).strip()

    conversation_id = body.get(
        "conversation_id"
    )

    if not message_text:

        return JsonResponse(
            {
                "success": False,
                "error": "Message is empty.",
            },
            status=400,
        )

    if len(message_text) > 5000:

        return JsonResponse(
            {
                "success": False,
                "error": "Message is too long.",
            },
            status=400,
        )

    conversation = None

    if conversation_id:

        conversation = (
            Conversation.objects
            .filter(
                id=conversation_id,
                student=request.user,
            )
            .first()
        )

    if conversation is None:

        conversation = Conversation.objects.create(
            student=request.user,
            title=generate_conversation_title(
                message_text
            ),
        )

    Message.objects.create(
        conversation=conversation,
        role="user",
        content=message_text,
    )

    student_name = get_student_name(request)

    system_prompt = build_ali_system_prompt(
        student_name
    )

    try:

        ai_response = generate_ali_response(
            system_prompt=system_prompt,
            user_message=message_text,
        )

    except OpenRouterError as error:

        return JsonResponse(
            {
                "success": False,
                "error": str(error),
                "conversation_id": conversation.id,
            },
            status=502,
        )

    Message.objects.create(
        conversation=conversation,
        role="assistant",
        content=ai_response,
    )

    conversation.save(update_fields=["last_message_at"])
    return JsonResponse(
        {
            "success": True,
            "response": ai_response,
            "conversation_id": conversation.id,
            "conversation_title": conversation.title,
        }
    )