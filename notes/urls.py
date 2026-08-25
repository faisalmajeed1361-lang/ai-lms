from django.urls import path
from . import views

urlpatterns = [
    path("upload/", views.upload_note, name="upload_notes"),
    path("<int:course_id>/", views.course_notes, name="course_notes"),
]