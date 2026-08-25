from django.urls import path
from . import views

app_name = "ai_tutor"

urlpatterns = [

    path(
        "",
        views.chat_home,
        name="chat_home",
    ),

    path(
        "new/",
        views.new_chat,
        name="new_chat",
    ),

    path(
        "session/<int:session_id>/",
        views.chat_session,
        name="chat_session",
    ),

    path(
        "send/",
        views.send_message,
        name="send_message",
    ),

    path(
        "delete/<int:session_id>/",
        views.delete_chat,
        name="delete_chat",
    ),
    path(
    "regenerate/<int:message_id>/",
    views.regenerate_response,
    name="regenerate_response",
),
    path(
        "download/pdf/<int:session_id>/",
        views.download_chat_pdf,
        name="download_chat_pdf",
    ),
    path(
        "export/txt/<int:session_id>/",
        views.export_chat_txt,
        name="export_chat_txt",
    ),
    path(
        "clear/<int:session_id>/",
        views.clear_chat,
        name="clear_chat",
    ),

]