from django.urls import path

from . import views


app_name = "notifications"


urlpatterns = [
    path(
        "",
        views.notification_list,
        name="notification_list",
    ),
    path(
        "open/<int:notification_id>/",
        views.open_notification,
        name="open_notification",
    ),
    path(
        "mark-all-read/",
        views.mark_all_read,
        name="mark_all_read",
    ),
]