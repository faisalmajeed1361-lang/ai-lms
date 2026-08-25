from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list(request):
    """Logged-in user ki complete notification list show karta hai."""

    notifications = request.user.notifications.all()
    selected_type = request.GET.get("type", "")

    valid_types = {
        value
        for value, label in Notification.TYPE_CHOICES
    }

    if selected_type in valid_types:
        notifications = notifications.filter(
            notification_type=selected_type
        )
    else:
        selected_type = ""

    context = {
        "notifications": notifications,
        "selected_type": selected_type,
        "notification_types": Notification.TYPE_CHOICES,
        "unread_count": request.user.notifications.filter(
            is_read=False
        ).count(),
    }

    return render(
        request,
        "notifications/notification_list.html",
        context,
    )


@login_required
def open_notification(request, notification_id):
    """Notification ko read mark karke uske safe internal link par bhejta hai."""

    notification = get_object_or_404(
        Notification,
        id=notification_id,
        user=request.user,
    )

    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])

    link = notification.link.strip()

    if link.startswith("/") and not link.startswith("//"):
        return redirect(link)

    return redirect("notifications:notification_list")


@login_required
@require_POST
def mark_all_read(request):
    """Current user ki tamam unread notifications ko read mark karta hai."""

    request.user.notifications.filter(
        is_read=False
    ).update(is_read=True)

    return redirect("notifications:notification_list")