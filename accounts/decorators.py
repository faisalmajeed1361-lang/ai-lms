from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect


def _home_for_user(user):
    role = getattr(user, "role", None)

    if user.is_superuser or role == "admin":
        return "admin_dashboard"

    if role == "teacher":
        return "teacher_dashboard"

    if role == "student":
        return "student_dashboard"

    return "login"


def _role_required(allowed_role, allow_superuser=False):
    def decorator(view_function):
        @wraps(view_function)
        def wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            role = getattr(request.user, "role", None)

            if role == allowed_role:
                return view_function(request, *args, **kwargs)

            if allow_superuser and request.user.is_superuser:
                return view_function(request, *args, **kwargs)

            return redirect(_home_for_user(request.user))

        return wrapped_view

    return decorator


student_required = _role_required("student")
teacher_required = _role_required("teacher")
admin_required = _role_required(
    "admin",
    allow_superuser=True,
)
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect


def _home_for_user(user):
    role = getattr(user, "role", None)

    if user.is_superuser or role == "admin":
        return "admin_dashboard"

    if role == "teacher":
        return "teacher_dashboard"

    if role == "student":
        return "student_dashboard"

    return "login"


def _role_required(
    allowed_role,
    allow_superuser=False,
):
    def decorator(view_function):
        @wraps(view_function)
        def wrapped_view(
            request,
            *args,
            **kwargs,
        ):
            if not request.user.is_authenticated:
                return redirect_to_login(
                    request.get_full_path()
                )

            # Superuser ko student ya teacher portal
            # access nahi diya jayega.
            if request.user.is_superuser:
                if allow_superuser:
                    return view_function(
                        request,
                        *args,
                        **kwargs,
                    )

                return redirect("admin_dashboard")

            role = getattr(
                request.user,
                "role",
                None,
            )

            if role == allowed_role:
                return view_function(
                    request,
                    *args,
                    **kwargs,
                )

            return redirect(
                _home_for_user(request.user)
            )

        return wrapped_view

    return decorator


student_required = _role_required(
    "student"
)

teacher_required = _role_required(
    "teacher"
)

admin_required = _role_required(
    "admin",
    allow_superuser=True,
)