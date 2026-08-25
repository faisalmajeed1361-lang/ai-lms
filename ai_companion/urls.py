from django.urls import path
from . import views

app_name = "ai_companion"

urlpatterns = [
    # Main Chat
    path("", views.chat_page, name="chat"),
    path("send/", views.send_message, name="send_message"),

    # Conversation
    path(
        "conversation/<int:conversation_id>/",
        views.conversation_detail,
        name="conversation_detail",
    ),

    # Rename
    path(
        "conversation/<int:conversation_id>/rename/",
        views.rename_conversation,
        name="rename_conversation",
    ),

    # Pin / Unpin
    path(
        "conversation/<int:conversation_id>/pin/",
        views.toggle_pin_conversation,
        name="toggle_pin_conversation",
    ),

    # Archive
    path(
        "conversation/<int:conversation_id>/archive/",
        views.archive_conversation,
        name="archive_conversation",
    ),

    # Restore
    path(
        "conversation/<int:conversation_id>/unarchive/",
        views.unarchive_conversation,
        name="unarchive_conversation",
    ),

    # Share
    path(
        "conversation/<int:conversation_id>/share/",
        views.share_conversation,
        name="share_conversation",
    ),

    # Disable Share
    path(
        "conversation/<int:conversation_id>/disable-share/",
        views.disable_share_conversation,
        name="disable_share_conversation",
    ),

    # Public Shared Conversation
    path(
        "shared/<uuid:share_token>/",
        views.shared_conversation,
        name="shared_conversation",
    ),

    # Delete
    path(
        "conversation/<int:conversation_id>/delete/",
        views.delete_conversation,
        name="delete_conversation",
    ),
     # ==============================
    # PDF UPLOAD
    # ==============================

    path(
        "upload-pdf/",
        views.upload_pdf,
        name="upload_pdf"
    ),
    # ==============================
    # IMAGE UPLOAD
    # ==============================

    path(
        "upload-image/",
        views.upload_image,
        name="upload_image"
    ),
    
]