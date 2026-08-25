from django.urls import path

from . import views


app_name = "ai_quiz"


urlpatterns = [
    path(
        "",
        views.quiz_home,
        name="quiz_home"
    ),

    path(
        "<int:quiz_id>/attempt/",
        views.quiz_attempt,
        name="quiz_attempt"
    ),

    path(
        "<int:quiz_id>/submit/",
        views.submit_quiz,
        name="submit_quiz"
    ),

    path(
        "<int:quiz_id>/delete/",
        views.delete_quiz,
        name="delete_quiz"
    ),
]