from django.urls import path

from . import views


urlpatterns = [
    # Old/general URL support.
    # /presentations/ ko student presentation page par bhejega.
    path(
        "",
        views.student_presentations,
        name="presentations_home",
    ),

    # Teacher presentation routes.
    path(
        "course/<int:course_id>/",
        views.presentation_list,
        name="presentation_list",
    ),

    path(
        "course/<int:course_id>/create/",
        views.create_presentation,
        name="create_presentation",
    ),

    path(
        "<int:presentation_id>/edit/",
        views.edit_presentation,
        name="edit_presentation",
    ),

    path(
        "<int:presentation_id>/delete/",
        views.delete_presentation,
        name="delete_presentation",
    ),

    # Student presentation routes.
    path(
        "student/",
        views.student_presentations,
        name="student_presentations",
    ),

    path(
        "student/<int:presentation_id>/submit/",
        views.submit_presentation,
        name="submit_presentation",
    ),

    # Teacher submission review routes.
    path(
        "<int:presentation_id>/submissions/",
        views.presentation_submissions,
        name="presentation_submissions",
    ),

    path(
        "submission/<int:submission_id>/review/",
        views.review_presentation_submission,
        name="review_presentation_submission",
    ),
]