from django import forms
from django.utils import timezone

from .models import Assignment


class AssignmentCreateForm(forms.ModelForm):
    class Meta:
        model = Assignment

        fields = [
            "course",
            "assignment_number",
            "title",
            "description",
            "due_date",
            "total_marks",
            "allow_resubmission",
        ]

        labels = {
            "course": "Course",
            "assignment_number": "Assignment Number",
            "title": "Assignment Topic",
            "description": "Assignment Instructions",
            "due_date": "Due Date",
            "total_marks": "Total Marks",
            "allow_resubmission": (
                "Allow students to submit again"
            ),
        }

        widgets = {
            "course": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),

            "assignment_number": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "placeholder": (
                        "For example: 1, 2 or 3"
                    ),
                    "min": 1,
                }
            ),

            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": (
                        "For example: Database Normalization"
                    ),
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 7,
                    "placeholder": (
                        "Write the assignment requirements "
                        "and instructions..."
                    ),
                }
            ),

            "due_date": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),

            "total_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                }
            ),

            "allow_resubmission": forms.CheckboxInput(
                attrs={
                    "class": "resubmission-checkbox",
                }
            ),
        }

    def clean_assignment_number(self):
        assignment_number = self.cleaned_data[
            "assignment_number"
        ]

        if assignment_number < 1:
            raise forms.ValidationError(
                "Assignment number 1 ya is se zyada hona chahiye."
            )

        return assignment_number

    def clean_due_date(self):
        due_date = self.cleaned_data["due_date"]

        if due_date < timezone.localdate():
            raise forms.ValidationError(
                "Due date past mein nahi ho sakti."
            )

        return due_date

    def clean(self):
        cleaned_data = super().clean()

        course = cleaned_data.get("course")
        assignment_number = cleaned_data.get(
            "assignment_number"
        )

        if course and assignment_number:
            duplicate_assignment = (
                Assignment.objects
                .filter(
                    course=course,
                    assignment_number=(
                        assignment_number
                    ),
                )
                .exclude(pk=self.instance.pk)
                .exists()
            )

            if duplicate_assignment:
                self.add_error(
                    "assignment_number",
                    (
                        f"Assignment {assignment_number} "
                        f"is course mein pehle se mojood hai."
                    ),
                )

        return cleaned_data