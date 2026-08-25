from django.urls import path
from . import views

urlpatterns = [
    path("my-courses/", views.my_courses, name="teacher_my_courses"),
]