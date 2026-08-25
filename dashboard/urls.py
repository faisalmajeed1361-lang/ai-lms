from django.urls import path
from django.views.generic import RedirectView

from . import views


app_name = "dashboard"


urlpatterns = [
    # Student dashboard redirect
    path(
        "student/",
        RedirectView.as_view(
            pattern_name="student_dashboard",
            permanent=False,
        ),
        name="student_dashboard",
    ),

    # Student learning subject
    path(
        "student/subjects/add/",
        views.add_learning_subject,
        name="add_learning_subject",
    ),

    # Student learning intelligence
    path(
        "student/learning-dna/",
        views.learning_dna,
        name="learning_dna",
    ),

    path(
        "student/misconceptions/",
        views.misconceptions,
        name="misconceptions",
    ),

    path(
        "student/skill-passport/",
        views.skill_passport,
        name="skill_passport",
    ),

    path(
        "student/learning-analytics/",
        views.learning_analytics,
        name="learning_analytics",
    ),

    path(
        "student/settings/",
        views.student_settings,
        name="student_settings",
    ),

    # Study planner
    path(
        "student/study-plan/",
        views.study_planner,
        name="study_planner",
    ),

    path(
        "student/study-plan/regenerate/",
        views.regenerate_study_plan,
        name="regenerate_study_plan",
    ),

    path(
        "student/study-plan/task/<int:task_id>/start/",
        views.start_study_plan_task,
        name="start_study_plan_task",
    ),

    path(
        "student/study-plan/task/<int:task_id>/complete/",
        views.complete_study_plan_task,
        name="complete_study_plan_task",
    ),

    path(
        "student/study-plan/task/<int:task_id>/skip/",
        views.skip_study_plan_task,
        name="skip_study_plan_task",
    ),

    # Teacher dashboard
    path(
        "teacher/",
        views.teacher_dashboard,
        name="teacher_dashboard",
    ),

    # Admin dashboard
    path(
        "admin/",
        views.admin_dashboard,
        name="admin_dashboard",
    ),
]