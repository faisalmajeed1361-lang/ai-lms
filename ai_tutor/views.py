import json
import re
from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from openai import OpenAI
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import ChatMessage, ChatSession
from .utils import render_markdown


def get_openrouter_client():
    api_key = getattr(settings, "OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY missing hai. .env file mein API key add karo."
        )

    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )


def generate_ai_response(chat_session, last_message_id=None):
    client = get_openrouter_client()

    conversation = [
        {
            "role": "system",
            "content": (
                "You are a professional educational AI Tutor inside an LMS. "
                "Always reply in English by default. "
                "Only reply in Urdu or Roman Urdu when the student explicitly "
                "asks for Urdu or Roman Urdu. "
                "If the student's question is written in English, the entire "
                "answer must be in English. "
                "Give clear, accurate and student-friendly answers. "
                "Explain difficult concepts step by step. "
                "Use Markdown headings, bullet points, numbered steps, tables "
                "and code blocks where useful. "
                "Use short practical examples. Correct obvious spelling mistakes "
                "silently and answer the intended question. "
                "Keep programming keywords and code in English."
            ),
        }
    ]

    previous_messages = chat_session.messages.all().order_by("created_at", "id")
    if last_message_id is not None:
        previous_messages = previous_messages.filter(id__lte=last_message_id)

    for chat_message in previous_messages:
        conversation.append(
            {"role": chat_message.role, "content": chat_message.message}
        )

    response = client.chat.completions.create(
        model="openrouter/free",
        messages=conversation,
        temperature=0.4,
        max_tokens=900,
    )

    ai_message = response.choices[0].message.content
    if not ai_message:
        return "Sorry, the AI Tutor returned an empty response."

    return ai_message.strip()


def clean_export_filename(title):
    filename = re.sub(r'[\\/:*?"<>|]+', "", title or "AI Tutor Chat").strip()
    return (filename or "AI Tutor Chat")[:80]


def get_chat_export_text(chat_session):
    messages = chat_session.messages.all().order_by("created_at", "id")
    export_time = timezone.localtime(timezone.now()).strftime("%d %B %Y, %I:%M %p")
    lines = [
        "=" * 65,
        "AI LMS - AI Tutor Conversation",
        "=" * 65,
        "",
        f"Chat Title: {chat_session.title}",
        f"Exported On: {export_time}",
        "",
    ]
    if not messages.exists():
        lines.append("This chat does not contain any messages.")
    for message in messages:
        role = "Student" if message.role == "user" else "AI Tutor"
        message_time = timezone.localtime(message.created_at).strftime(
            "%d %b %Y, %I:%M %p"
        )
        lines.extend(
            [
                "-" * 65,
                f"{role} - {message_time}",
                "-" * 65,
                message.message.strip(),
                "",
            ]
        )
    return "\n".join(lines)


def add_pdf_page_number(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"Page {canvas.getPageNumber()}")
    canvas.restoreState()


@login_required
def chat_home(request):
    latest_session = ChatSession.objects.filter(user=request.user).order_by("-updated_at").first()
    if latest_session:
        return redirect("ai_tutor:chat_session", session_id=latest_session.id)
    return redirect("ai_tutor:new_chat")


@login_required
def new_chat(request):
    chat_session = ChatSession.objects.create(user=request.user, title="New Chat")
    return redirect("ai_tutor:chat_session", session_id=chat_session.id)


@login_required
def chat_session(request, session_id):
    active_session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    chat_sessions = ChatSession.objects.filter(user=request.user).order_by("-updated_at")
    database_messages = active_session.messages.all().order_by("created_at", "id")
    chat_messages = [
        {
            "id": message.id,
            "role": message.role,
            "message": message.message,
            "html": render_markdown(message.message) if message.role == "assistant" else "",
            "created_at": message.created_at,
        }
        for message in database_messages
    ]
    return render(request, "ai_tutor/chat.html", {
        "active_session": active_session,
        "chat_sessions": chat_sessions,
        "chat_messages": chat_messages,
    })


@login_required
@require_POST
def send_message(request):
    try:
        if "application/json" in request.headers.get("Content-Type", ""):
            data = json.loads(request.body)
            session_id = data.get("session_id")
            user_message = data.get("message", "").strip()
        else:
            session_id = request.POST.get("session_id")
            user_message = request.POST.get("message", "").strip()

        if not session_id:
            return JsonResponse({"success": False, "error": "Chat session ID missing hai."}, status=400)
        if not user_message:
            return JsonResponse({"success": False, "error": "Message empty nahi ho sakta."}, status=400)

        active_session = get_object_or_404(ChatSession, id=session_id, user=request.user)
        user_chat_message = ChatMessage.objects.create(
            session=active_session, role="user", message=user_message
        )

        if active_session.title == "New Chat":
            active_session.title = user_message[:45] + ("..." if len(user_message) > 45 else "")
            active_session.save(update_fields=["title", "updated_at"])

        ai_response = generate_ai_response(active_session)
        assistant_chat_message = ChatMessage.objects.create(
            session=active_session, role="assistant", message=ai_response
        )
        active_session.save()

        return JsonResponse({
            "success": True,
            "user_message": {
                "id": user_chat_message.id,
                "role": user_chat_message.role,
                "message": user_chat_message.message,
            },
            "assistant_message": {
                "id": assistant_chat_message.id,
                "role": assistant_chat_message.role,
                "message": assistant_chat_message.message,
                "html": render_markdown(assistant_chat_message.message),
            },
            "session_id": active_session.id,
            "session_title": active_session.title,
            "session_url": reverse("ai_tutor:chat_session", kwargs={"session_id": active_session.id}),
        })
    except json.JSONDecodeError:
        return JsonResponse({"success": False, "error": "Invalid JSON data receive hua."}, status=400)
    except Exception as error:
        print("Send Message Error:", error)
        return JsonResponse({"success": False, "error": "Message send karte waqt error aaya."}, status=500)


@login_required
@require_POST
def regenerate_response(request, message_id):
    try:
        assistant_message = get_object_or_404(
            ChatMessage, id=message_id, role="assistant", session__user=request.user
        )
        previous_user_message = ChatMessage.objects.filter(
            session=assistant_message.session,
            role="user",
            id__lt=assistant_message.id,
        ).order_by("-id").first()
        if previous_user_message is None:
            return JsonResponse({"success": False, "error": "Is response se pehle user question nahi mila."}, status=400)

        new_response = generate_ai_response(
            assistant_message.session,
            last_message_id=previous_user_message.id,
        )
        assistant_message.message = new_response
        assistant_message.save(update_fields=["message"])
        assistant_message.session.save()
        return JsonResponse({
            "success": True,
            "assistant_message": {
                "id": assistant_message.id,
                "message": assistant_message.message,
                "html": render_markdown(assistant_message.message),
            },
        })
    except Exception as error:
        print("Regenerate Response Error:", error)
        return JsonResponse({"success": False, "error": "Response regenerate nahi ho saka."}, status=500)


@login_required
@require_POST
def clear_chat(request, session_id):
    try:
        active_session = get_object_or_404(ChatSession, id=session_id, user=request.user)
        deleted_count = active_session.messages.count()
        active_session.messages.all().delete()
        active_session.title = "New Chat"
        active_session.save(update_fields=["title", "updated_at"])
        return JsonResponse({
            "success": True,
            "message": "Chat successfully clear ho gayi.",
            "deleted_messages": deleted_count,
            "session_id": active_session.id,
            "session_title": active_session.title,
        })
    except Exception as error:
        print("Clear Chat Error:", error)
        return JsonResponse({"success": False, "error": "Chat clear nahi ho saki."}, status=500)


@login_required
def export_chat_txt(request, session_id):
    active_session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    chat_text = get_chat_export_text(active_session)
    filename = clean_export_filename(active_session.title)
    response = HttpResponse("\ufeff" + chat_text, content_type="text/plain; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}.txt"'
    return response


@login_required
def download_chat_pdf(request, session_id):
    active_session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    messages = active_session.messages.all().order_by("created_at", "id")
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title=active_session.title,
        author="AI LMS - AI Tutor",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AITutorTitle", parent=styles["Title"], fontSize=22, leading=27,
        textColor=colors.HexColor("#172033"), alignment=TA_CENTER, spaceAfter=8
    )
    subtitle_style = ParagraphStyle(
        "AITutorSubtitle", parent=styles["Normal"], fontSize=10, leading=14,
        textColor=colors.HexColor("#6B7280"), alignment=TA_CENTER, spaceAfter=18
    )
    body_style = ParagraphStyle(
        "ChatBody", parent=styles["BodyText"], fontSize=10, leading=15,
        textColor=colors.HexColor("#1F2937")
    )
    user_body_style = ParagraphStyle(
        "UserChatBody", parent=body_style, textColor=colors.white
    )
    time_style = ParagraphStyle(
        "MessageTime", parent=styles["Normal"], fontSize=8, leading=10,
        textColor=colors.HexColor("#6B7280")
    )
    user_time_style = ParagraphStyle(
        "UserMessageTime", parent=time_style, textColor=colors.HexColor("#DBEAFE")
    )
    story = [
        Paragraph("AI LMS", title_style),
        Paragraph("AI Tutor Conversation", subtitle_style),
    ]
    exported_on = timezone.localtime(timezone.now()).strftime("%d %B %Y, %I:%M %p")
    info = Table([
        [Paragraph("<b>Chat Title</b>", body_style), Paragraph(escape(active_session.title), body_style)],
        [Paragraph("<b>Exported On</b>", body_style), Paragraph(exported_on, body_style)],
    ], colWidths=[35 * mm, 120 * mm])
    info.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF6FF")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([info, Spacer(1, 16)])

    if not messages.exists():
        story.append(Paragraph("This chat does not contain any messages.", body_style))

    for message in messages:
        is_user = message.role == "user"
        role_name = "Student" if is_user else "AI Tutor"
        message_time = timezone.localtime(message.created_at).strftime("%d %b %Y, %I:%M %p")
        content = escape(message.message).replace("\n", "<br/>")
        cells = [[[
            Paragraph(f"<b>{role_name}</b>", user_body_style if is_user else body_style),
            Spacer(1, 5),
            Paragraph(content, user_body_style if is_user else body_style),
            Spacer(1, 6),
            Paragraph(message_time, user_time_style if is_user else time_style),
        ]]]
        table = Table(cells, colWidths=[155 * mm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#2563EB") if is_user else colors.HexColor("#F8FAFC")),
            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#2563EB") if is_user else colors.HexColor("#D1D5DB")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.extend([table, Spacer(1, 10)])

    document.build(story, onFirstPage=add_pdf_page_number, onLaterPages=add_pdf_page_number)
    pdf_data = buffer.getvalue()
    buffer.close()
    filename = clean_export_filename(active_session.title)
    response = HttpResponse(pdf_data, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}.pdf"'
    return response


@login_required
@require_POST
def delete_chat(request, session_id):
    active_session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    active_session.delete()
    next_session = ChatSession.objects.filter(user=request.user).order_by("-updated_at").first()
    if next_session:
        return redirect("ai_tutor:chat_session", session_id=next_session.id)
    return redirect("ai_tutor:new_chat")