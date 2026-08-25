from django import forms

from .models import (
    Presentation,
    PresentationSubmission,
)


# ============================================================
# Teacher Presentation Topic Form
# Teacher sirf topic, instructions, marks aur date set karega.
# ============================================================

class PresentationForm(forms.ModelForm):

    class Meta:
        model = Presentation

        fields = [
            "title",
            "description",
            "total_marks",
            "due_date",
            "extended_due_date",
            "allow_late_submission",
            "status",
        ]

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter presentation topic",
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Enter presentation instructions "
                        "or topic details"
                    ),
                }
            ),

            "total_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                }
            ),

            "due_date": forms.DateTimeInput(
                attrs={
                    "class": "form-control",
                    "type": "datetime-local",
                },
                format="%Y-%m-%dT%H:%M",
            ),

            "extended_due_date": forms.DateTimeInput(
                attrs={
                    "class": "form-control",
                    "type": "datetime-local",
                },
                format="%Y-%m-%dT%H:%M",
            ),

            "status": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),

            "allow_late_submission": (
                forms.CheckboxInput(
                    attrs={
                        "class": "checkbox-input",
                    }
                )
            ),
        }

        labels = {
            "title": "Presentation Topic",
            "description": "Instructions / Details",
            "total_marks": "Total Marks",
            "due_date": "Due Date",
            "extended_due_date": (
                "Extended Due Date"
            ),
            "allow_late_submission": (
                "Allow Late Submission"
            ),
            "status": "Status",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["due_date"].input_formats = [
            "%Y-%m-%dT%H:%M",
        ]

        self.fields[
            "extended_due_date"
        ].input_formats = [
            "%Y-%m-%dT%H:%M",
        ]

    def clean(self):
        cleaned_data = super().clean()

        due_date = cleaned_data.get("due_date")
        extended_due_date = cleaned_data.get(
            "extended_due_date"
        )

        if (
            due_date
            and extended_due_date
            and extended_due_date <= due_date
        ):
            self.add_error(
                "extended_due_date",
                (
                    "Extended due date must be later "
                    "than the original due date."
                ),
            )

        return cleaned_data


# ============================================================
# Student Presentation Upload Form
# File sirf student upload karega.
# ============================================================

class PresentationSubmissionForm(forms.ModelForm):

    class Meta:
        model = PresentationSubmission

        fields = [
            "file",
        ]

        widgets = {
            "file": forms.ClearableFileInput(
                attrs={
                    "class": "form-control",
                    "accept": ".pdf,.ppt,.pptx",
                }
            ),
        }

        labels = {
            "file": "Upload Your Presentation",
        }

        help_texts = {
            "file": (
                "PDF, PPT ya PPTX file upload karein. "
                "Maximum size 3 MB."
            ),
        }

    def clean_file(self):
        uploaded_file = self.cleaned_data.get(
            "file"
        )

        if (
            uploaded_file
            and uploaded_file.size
            > 3 * 1024 * 1024
        ):
            raise forms.ValidationError(
                "File size must not exceed 3 MB."
            )

        return uploaded_file


# ============================================================
# Teacher Submission Review Form
# ============================================================

class PresentationReviewForm(forms.ModelForm):

    class Meta:
        model = PresentationSubmission

        fields = [
            "marks",
            "remarks",
        ]

        widgets = {
            "marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 0,
                    "placeholder": "Enter marks",
                }
            ),

            "remarks": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": (
                        "Enter remarks or feedback"
                    ),
                }
            ),
        }

    def __init__(
        self,
        *args,
        presentation=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.presentation = presentation

        if presentation is not None:
            self.fields[
                "marks"
            ].widget.attrs["max"] = (
                presentation.total_marks
            )

    def clean_marks(self):
        marks = self.cleaned_data.get("marks")

        if marks is None:
            return marks

        if marks < 0:
            raise forms.ValidationError(
                "Marks cannot be negative."
            )

        if (
            self.presentation is not None
            and marks
            > self.presentation.total_marks
        ):
            raise forms.ValidationError(
                (
                    "Marks cannot exceed "
                    f"{self.presentation.total_marks}."
                )
            )

        return marks