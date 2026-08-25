from django.urls import path
from . import views

app_name = "ai_notes"

urlpatterns = [
    path("", views.notes_home, name="notes_home"),
]