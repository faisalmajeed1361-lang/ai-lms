from functools import wraps

from django.contrib.auth.decorators import (
    login_required,
)
from django.core.exceptions import PermissionDenied

from .services import get_user_institution


def active_institution_required(view_function):
    """
    Require login and an active assigned institution.
    """

    @login_required
    @wraps(view_function)
    def wrapped_view(request, *args, **kwargs):
        get_user_institution(request.user)

        return view_function(
            request,
            *args,
            **kwargs,
        )

    return wrapped_view


def institution_admin_required(view_function):
    """
    Allow technical superuser or institution admin only.
    """

    @login_required
    @wraps(view_function)
    def wrapped_view(request, *args, **kwargs):
        user = request.user

        if user.is_superuser:
            return view_function(
                request,
                *args,
                **kwargs,
            )

        if getattr(user, "role", None) != "admin":
            raise PermissionDenied(
                "Institution admin access required."
            )

        get_user_institution(user)

        return view_function(
            request,
            *args,
            **kwargs,
        )

    return wrapped_view