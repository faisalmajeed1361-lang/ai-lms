from django.urls import path

from . import views


urlpatterns = [
    # ========================================================
    # Teacher Quiz Routes
    # ========================================================

    path(
        "teacher/create/",
        views.create_quiz,
        name="create_quiz",
    ),

    path(
        "teacher/list/",
        views.teacher_quiz_list,
        name="teacher_quiz_list",
    ),

    path(
        "teacher/<int:quiz_id>/questions/",
        views.manage_questions,
        name="manage_questions",
    ),
    path(
    "student/result/<int:attempt_id>/",
    views.student_quiz_result,
    name="student_quiz_result",
),
    path(
        "teacher/grading/",
        views.pending_quiz_grading,
        name="pending_quiz_grading",
    ),

    path(
        "teacher/grading/<int:attempt_id>/",
        views.grade_quiz_attempt,
        name="grade_quiz_attempt",
    ),

    path(
        "teacher/<int:quiz_id>/delete/",
        views.delete_quiz,
        name="delete_quiz",
    ),

    # ========================================================
    # Student Quiz Routes
    # ========================================================
    path(
    "teacher/<int:quiz_id>/publish/",
    views.publish_quiz,
    name="publish_quiz",
),
    path(
        "student/",
        views.student_quiz_list,
        name="student_quiz_list",
    ),

    path(
        "student/<int:quiz_id>/start/",
        views.start_quiz,
        name="start_quiz",
    ),

    path(
        "student/<int:quiz_id>/submit/",
        views.submit_quiz,
        name="submit_quiz",
    ),
]