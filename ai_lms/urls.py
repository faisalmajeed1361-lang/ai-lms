from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("ai-notes/", include("ai_notes.urls")),
    path("ai-assignment/", include("ai_assignment.urls")),
    path("ai-code/", include("ai_code.urls")),
    path("ai-tutor/", include("ai_tutor.urls")),
    path("courses/", include("courses.urls")),
    path("notes/", include("notes.urls")),
    path("assignments/", include("assignments.urls")),
    path("attendance/", include("attendance.urls")),
    path("results/", include("results.urls")),
    path("fees/", include("fees.urls")),
    path("exams/", include("exams.urls")),
    path("notifications/", include("notifications.urls")),
    path("quizzes/", include("quizzes.urls")),
    path("presentations/", include("presentations.urls")),
    path("gradebook/", include("gradebook.urls")),
    path("ai-quiz/", include("ai_quiz.urls")),
    path("", include("accounts.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("admin/", admin.site.urls),
    path("ali/", include("ai_companion.urls")),
    path("students/",include("students.urls"),),
        path(
        "system/",
        include("system_backup.urls"),
    ),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )