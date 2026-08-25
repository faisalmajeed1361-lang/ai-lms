from django import forms

from .models import Course


class CourseForm(forms.ModelForm):
    """
    Universal course form for school, college, university,
    test preparation, professional and self-study courses.
    """

    class Meta:
        model = Course

        fields = (
            "title",
            "code",
            "description",
            "teacher",
            "learning_type",
            "level_name",
            "difficulty",
            "course_type",
            "credits",
            "semester",
            "is_self_paced",
        )

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": (
                        "Example: Mathematics, Django Basics"
                    ),
                }
            ),
            "code": forms.TextInput(
                attrs={
                    "placeholder": (
                        "Example: MATH-10, MDCAT-BIO"
                    ),
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": (
                        "Describe the course objectives "
                        "and learning outcomes."
                    ),
                }
            ),
            "level_name": forms.TextInput(
                attrs={
                    "placeholder": (
                        "Grade 10, First Year, Semester 3, "
                        "MDCAT 2026 or Beginner"
                    ),
                }
            ),
            "credits": forms.NumberInput(
                attrs={
                    "min": 0,
                }
            ),
        }

        help_texts = {
            "semester": (
                "Optional. Mainly used for university courses."
            ),
            "credits": (
                "Use 0 if credit hours do not apply."
            ),
            "level_name": (
                "Required for non-university learning types."
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        learning_type = cleaned_data.get(
            "learning_type"
        )
        level_name = (
            cleaned_data.get("level_name") or ""
        ).strip()
        semester = cleaned_data.get("semester")

        # A flexible level is necessary for education types
        # that do not use university semesters.
        if (
            learning_type != "university"
            and not level_name
        ):
            self.add_error(
                "level_name",
                (
                    "Enter a level such as Grade 10, "
                    "First Year, MDCAT 2026 or Beginner."
                ),
            )

        # University courses need either a flexible level
        # or the legacy semester selection.
        if (
            learning_type == "university"
            and not level_name
            and not semester
        ):
            self.add_error(
                "level_name",
                (
                    "Enter a level name or select "
                    "a university semester."
                ),
            )

        # Semester is not relevant for non-university courses.
        if learning_type != "university":
            cleaned_data["semester"] = ""

        cleaned_data["level_name"] = level_name

        return cleaned_data