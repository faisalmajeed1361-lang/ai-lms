from django.urls import path

from . import views


urlpatterns = [
    # =====================================================
    # Authentication
    # =====================================================

    path(
        "",
        views.login_view,
        name="home",
    ),

    path(
        "register/",
        views.register_view,
        name="register",
    ),

    path(
        "login/",
        views.login_view,
        name="login",
    ),

    path(
        "logout/",
        views.logout_view,
        name="logout",
    ),

    # =====================================================
    # Student Portal
    # =====================================================

    path(
        "student/dashboard/",
        views.student_dashboard,
        name="student_dashboard",
    ),

    # =====================================================
    # Teacher Portal
    # =====================================================

    path(
        "teacher/dashboard/",
        views.teacher_dashboard,
        name="teacher_dashboard",
    ),

    path(
        "teacher/my-courses/",
        views.teacher_my_courses,
        name="teacher_my_courses",
    ),

    # =====================================================
    # Admin Portal
    # =====================================================

    path(
        "lms-admin/dashboard/",
        views.admin_dashboard,
        name="admin_dashboard",
    ),
]