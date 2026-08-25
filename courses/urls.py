from django.urls import path
from . import views

urlpatterns = [

path('', views.course_list, name='course_list'),
path('<int:course_id>/', views.course_detail, name='course_detail'),
path('<int:course_id>/enroll/', views.enroll_course, name='enroll_course'),
path('my-courses/', views.my_courses, name='my_courses'),
path(
    "teacher/class/<int:course_id>/",
    views.teacher_class_workspace,
    name="teacher_class_workspace"
),
]