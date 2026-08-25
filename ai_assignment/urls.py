from django.urls import path

from . import views


app_name = "ai_assignment"


urlpatterns = [
    path(
        "",
        views.assignment_home,
        name="assignment_home",
    ),
]