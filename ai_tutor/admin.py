from django.contrib import admin
from .models import ChatSession, ChatMessage


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("role", "message", "created_at")
    can_delete = False


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "title",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "title",
    )

    list_filter = (
        "created_at",
        "updated_at",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    inlines = [ChatMessageInline]


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "session",
        "role",
        "short_message",
        "created_at",
    )

    search_fields = (
        "message",
        "session__title",
        "session__user__username",
    )

    list_filter = (
        "role",
        "created_at",
    )

    readonly_fields = (
        "created_at",
    )

    def short_message(self, obj):
        if len(obj.message) > 70:
            return obj.message[:70] + "..."
        return obj.message

    short_message.short_description = "Message"