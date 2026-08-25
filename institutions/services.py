from django.core.exceptions import PermissionDenied


def get_user_institution(user):
    """
    Return the logged-in user's active institution.

    Superuser ko all-institution access diya jata hai,
    isliye superuser ke liye None return hota hai.
    """

    if not user or not user.is_authenticated:
        raise PermissionDenied(
            "Login required."
        )

    if user.is_superuser:
        return None

    institution = getattr(
        user,
        "institution",
        None,
    )

    if institution is None:
        raise PermissionDenied(
            "Aapke account ko institution assign "
            "nahi kiya gaya."
        )

    if not institution.is_active:
        raise PermissionDenied(
            "Aapka institution inactive hai."
        )

    return institution


def scope_queryset_by_institution(
    queryset,
    user,
    institution_lookup="institution",
):
    """
    QuerySet ko logged-in user's institution tak limit karein.

    Examples:

    Course:
        institution_lookup="institution"

    Enrollment:
        institution_lookup="course__institution"

    Quiz:
        institution_lookup="course__institution"

    StudentProfile:
        institution_lookup="user__institution"
    """

    institution = get_user_institution(user)

    if institution is None:
        # Technical superuser can access every institution.
        return queryset

    filter_keyword = {
        institution_lookup: institution,
    }

    return queryset.filter(
        **filter_keyword
    )


def user_can_access_institution(
    user,
    institution,
):
    """
    Check whether user can access a specific institution.
    """

    if not user or not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    return (
        user.institution_id
        == getattr(institution, "id", None)
    )


def enforce_same_institution(
    user,
    institution,
):
    """
    Raise PermissionDenied when another institution's
    record is requested.
    """

    if not user_can_access_institution(
        user,
        institution,
    ):
        raise PermissionDenied(
            "Aap doosre institution ka data "
            "access nahi kar sakte."
        )