from django.urls import path

from . import views


urlpatterns = [
    path(
        "create/",
        views.create_assignment,
        name="create_assignment",
    ),

    path(
        "student/",
        views.student_assignments,
        name="student_assignments",
    ),

    path(
        "submit/<int:assignment_id>/",
        views.submit_assignment,
        name="submit_assignment",
    ),

    path(
        "delete/<int:assignment_id>/",
        views.delete_assignment,
        name="delete_assignment",
    ),

    path(
        "submissions/review/",
        views.review_submissions,
        name="review_submissions",
    ),

    # Dynamic course route hamesha end mein rakho.
    path(
        "<int:course_id>/",
        views.course_assignments,
        name="course_assignments",
    ),
]