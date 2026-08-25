from django.urls import path

from . import views


app_name = "ai_code"


urlpatterns = [
    path(
        "",
        views.code_home,
        name="code_home",
    ),
]