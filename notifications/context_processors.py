def notification_context(request):
    """Navbar ke liye unread count aur latest unread items available karta hai."""

    if not request.user.is_authenticated:
        return {
            "unread_notification_count": 0,
            "navbar_notifications": [],
        }

    unread_notifications = request.user.notifications.filter(
        is_read=False
    )

    return {
        "unread_notification_count": unread_notifications.count(),
        "navbar_notifications": unread_notifications[:5],
    }

