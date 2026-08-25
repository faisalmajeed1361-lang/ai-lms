import json
import uuid
import os 
from PyPDF2 import PdfReader
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods,
)

from .models import Conversation, Message
from .services.openrouter import OpenRouterError, generate_ali_response
from .services.prompts import build_ali_system_prompt
from students.services.progress import (
    record_learning_activity,
)


def get_student_name(request):
    user = request.user
    return (
        user.get_full_name().strip()
        or user.first_name
        or user.username
    )


def generate_conversation_title(message_text):
    title = " ".join(message_text.split()).strip()

    if len(title) > 60:
        return title[:57].rstrip() + "..."

    return title or "New Conversation"


def parse_json_body(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def get_user_conversation(
    request,
    conversation_id,
    include_archived=False,
):
    filters = {
        "id": conversation_id,
        "student": request.user,
    }

    if not include_archived:
        filters["is_archived"] = False

    return Conversation.objects.filter(**filters).first()


@login_required
@require_GET
def chat_page(request):
    conversations = Conversation.objects.filter(
        student=request.user,
        is_archived=False,
    ).order_by(
        "-is_pinned",
        "-last_message_at",
    )[:50]

    archived_conversations = Conversation.objects.filter(
        student=request.user,
        is_archived=True,
    ).order_by(
        "-last_message_at",
    )[:50]

    return render(
        request,
        "ai_companion/chat.html",
        {
            "student_name": get_student_name(request),
            "conversations": conversations,
            "archived_conversations": archived_conversations,
        },
    )


@login_required
@require_POST
def send_message(request):
    body = parse_json_body(request)

    if body is None:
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

    learning_subject_id = body.get(
        "learning_subject_id"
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
        conversation = get_user_conversation(
            request,
            conversation_id,
        )

        if conversation is None:
            return JsonResponse(
                {
                    "success": False,
                    "error": "Conversation was not found.",
                },
                status=404,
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

    try:
        ai_response = generate_ali_response(
            system_prompt=build_ali_system_prompt(
                get_student_name(request)
            ),
            user_message=message_text,
        )
    except OpenRouterError as error:
        return JsonResponse(
            {
                "success": False,
                "error": str(error),
                "conversation_id": conversation.id,
                "conversation_title": conversation.title,
            },
            status=502,
        )

    Message.objects.create(
        conversation=conversation,
        role="assistant",
        content=ai_response,
    )

    conversation.save()

    learning_progress = record_learning_activity(
        user=request.user,
        student_subject_id=learning_subject_id,
        activity_type="ali_chat",
        title=(
            f"ALI chat: {conversation.title}"
        ),
        requested_progress=1,
        metadata={
            "conversation_id": conversation.id,
            "message_id": conversation.messages.last().id,
        },
    )

    return JsonResponse(
        {
            "success": True,
            "response": ai_response,
            "conversation_id": conversation.id,
            "conversation_title": conversation.title,
            "is_pinned": conversation.is_pinned,
            "is_archived": conversation.is_archived,
            "is_shared": conversation.is_shared,
            "learning_progress": {
                "progress_awarded": (
                    learning_progress[
                        "progress_awarded"
                    ]
                ),
                "progress_percentage": (
                    learning_progress[
                        "progress_percentage"
                    ]
                ),
                "subject_name": (
                    learning_progress.get(
                        "subject_name"
                    )
                ),
            },
        }
    )


@login_required
@require_GET
def conversation_detail(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    return JsonResponse(
        {
            "success": True,
            "conversation": {
                "id": conversation.id,
                "title": conversation.title,
                "is_pinned": conversation.is_pinned,
                "is_archived": conversation.is_archived,
                "is_shared": conversation.is_shared,
                "messages": [
                    {
                        "id": message.id,
                        "role": message.role,
                        "content": message.content,
                        "created_at": message.created_at.isoformat(),
                    }
                    for message in conversation.messages.all()
                ],
            },
        }
    )


@login_required
@require_POST
def rename_conversation(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    body = parse_json_body(request)

    if body is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid request data.",
            },
            status=400,
        )

    title = " ".join(
        str(body.get("title", "")).split()
    ).strip()

    if not title:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation title is required.",
            },
            status=400,
        )

    if len(title) > 200:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation title is too long.",
            },
            status=400,
        )

    conversation.title = title
    conversation.save(
        update_fields=[
            "title",
            "updated_at",
        ]
    )

    return JsonResponse(
        {
            "success": True,
            "conversation_id": conversation.id,
            "conversation_title": conversation.title,
        }
    )


@login_required
@require_POST
def toggle_pin_conversation(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    conversation.is_pinned = (
        not conversation.is_pinned
    )

    conversation.save(
        update_fields=[
            "is_pinned",
            "updated_at",
        ]
    )

    return JsonResponse(
        {
            "success": True,
            "conversation_id": conversation.id,
            "is_pinned": conversation.is_pinned,
        }
    )


@login_required
@require_POST
def archive_conversation(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    conversation.is_archived = True
    conversation.is_pinned = False

    conversation.save(
        update_fields=[
            "is_archived",
            "is_pinned",
            "updated_at",
        ]
    )

    return JsonResponse(
        {
            "success": True,
            "conversation_id": conversation.id,
            "is_archived": True,
            "message": "Conversation archived successfully.",
        }
    )


@login_required
@require_POST
def unarchive_conversation(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
        include_archived=True,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    if not conversation.is_archived:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation is not archived.",
            },
            status=400,
        )

    conversation.is_archived = False

    conversation.save(
        update_fields=[
            "is_archived",
            "updated_at",
        ]
    )

    return JsonResponse(
        {
            "success": True,
            "conversation_id": conversation.id,
            "is_archived": False,
            "conversation_title": conversation.title,
            "message": "Conversation restored successfully.",
        }
    )


@login_required
@require_POST
def share_conversation(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
        include_archived=True,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    if not conversation.share_token:
        conversation.share_token = uuid.uuid4()

    conversation.is_shared = True

    conversation.save(
        update_fields=[
            "is_shared",
            "share_token",
            "updated_at",
        ]
    )

    share_url = request.build_absolute_uri(
        f"/ali/shared/{conversation.share_token}/"
    )

    return JsonResponse(
        {
            "success": True,
            "conversation_id": conversation.id,
            "is_shared": True,
            "share_url": share_url,
        }
    )


@login_required
@require_POST
def disable_share_conversation(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
        include_archived=True,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    conversation.is_shared = False

    conversation.save(
        update_fields=[
            "is_shared",
            "updated_at",
        ]
    )

    return JsonResponse(
        {
            "success": True,
            "conversation_id": conversation.id,
            "is_shared": False,
            "message": "Share link disabled successfully.",
        }
    )


@require_GET
def shared_conversation(
    request,
    share_token,
):
    conversation = get_object_or_404(
        Conversation,
        share_token=share_token,
        is_shared=True,
    )

    return render(
        request,
        "ai_companion/shared_conversation.html",
        {
            "conversation": conversation,
            "messages": conversation.messages.all(),
        },
    )


@login_required
@require_http_methods(["DELETE"])
def delete_conversation(
    request,
    conversation_id,
):
    conversation = get_user_conversation(
        request,
        conversation_id,
        include_archived=True,
    )

    if conversation is None:
        return JsonResponse(
            {
                "success": False,
                "error": "Conversation was not found.",
            },
            status=404,
        )

    conversation.delete()

    return JsonResponse(
        {
            "success": True,
            "conversation_id": conversation_id,
        }
    )

# =========================================================
# PDF UPLOAD
# =========================================================

@require_POST
def upload_pdf(request):

    if "file" not in request.FILES:

        return JsonResponse(
            {
                "success": False,
                "error": "No PDF file selected."
            },
            status=400
        )


    pdf_file = request.FILES["file"]


    # Check extension

    if not pdf_file.name.lower().endswith(".pdf"):

        return JsonResponse(
            {
                "success": False,
                "error": "Only PDF files are allowed."
            },
            status=400
        )


    try:

        # Read PDF

        reader = PdfReader(
            pdf_file
        )


        extracted_text = ""


        for page in reader.pages:

            text = page.extract_text()


            if text:

                extracted_text += (
                    text +
                    "\n"
                )


        # Check text

        if not extracted_text.strip():

            return JsonResponse(
                {
                    "success": False,
                    "error":
                        "Could not extract text from this PDF."
                },
                status=400
            )


        # Limit text

        extracted_text = (
            extracted_text[:50000]
        )


        return JsonResponse(
            {
                "success": True,

                "filename":
                    pdf_file.name,

                "text":
                    extracted_text
            }
        )


    except Exception as e:

        return JsonResponse(
            {
                "success": False,

                "error":
                    str(e)
            },
            status=500
        )

# =========================================================
# IMAGE UPLOAD
# =========================================================

@require_POST
def upload_image(request):

    if "image" not in request.FILES:

        return JsonResponse(
            {
                "success": False,
                "error": "No image selected."
            },
            status=400
        )


    image = request.FILES["image"]


    allowed_extensions = [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    ]


    extension = os.path.splitext(
        image.name
    )[1].lower()


    if extension not in allowed_extensions:

        return JsonResponse(
            {
                "success": False,
                "error":
                    "Unsupported image format."
            },
            status=400
        )


    try:

        # Yahan image AI processing
        # baad mein OpenAI Vision API
        # ke saath connect karenge.


        return JsonResponse(
            {
                "success": True,

                "filename":
                    image.name,

                "message":
                    "Image uploaded successfully."
            }
        )


    except Exception as e:

        return JsonResponse(
            {
                "success": False,

                "error":
                    str(e)
            },
            status=500
        )