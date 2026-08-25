from django.db import migrations


DEFAULT_INSTITUTION_NAME = "AI LMS Main Institution"
DEFAULT_INSTITUTION_CODE = "AI-LMS-MAIN"


def assign_default_institution(apps, schema_editor):
    Institution = apps.get_model(
        "institutions",
        "Institution",
    )

    User = apps.get_model(
        "accounts",
        "User",
    )

    Course = apps.get_model(
        "courses",
        "Course",
    )

    default_institution, _ = (
        Institution.objects.get_or_create(
            code=DEFAULT_INSTITUTION_CODE,
            defaults={
                "name": DEFAULT_INSTITUTION_NAME,
                "institution_type": "academy",
                "city": "",
                "email": "",
                "phone": "",
                "address": "",
                "principal_name": "",
                "registration_number": "",
                "is_active": True,
            },
        )
    )

    # Existing students, teachers and admins.
    User.objects.filter(
        institution__isnull=True,
    ).update(
        institution=default_institution,
    )

    # Existing courses.
    Course.objects.filter(
        institution__isnull=True,
    ).update(
        institution=default_institution,
    )


def reverse_migration(apps, schema_editor):
    """
    Institution assignments intentionally remain intact during
    migration reversal to prevent accidental data loss.
    """
    pass


class Migration(migrations.Migration):

    dependencies = [
        (
            "institutions",
            "0001_initial",
        ),
        (
            "accounts",
            "0002_user_institution_alter_user_role",
        ),
        (
            "courses",
            "0006_course_institution",
        ),
    ]

    operations = [
        migrations.RunPython(
            assign_default_institution,
            reverse_migration,
        ),
    ]