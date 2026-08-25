from django import forms

from .models import AIAssignment


class AIAssignmentGeneratorForm(forms.ModelForm):

    class Meta:
        model = AIAssignment

        fields = [
            "subject",
            "topic",
            "assignment_type",
            "difficulty",
            "number_of_questions",
            "requirements",
        ]

        widgets = {
            "subject": forms.TextInput(
                attrs={
                    "placeholder": "Enter Subject",
                }
            ),

            "topic": forms.TextInput(
                attrs={
                    "placeholder": "Enter Topic",
                }
            ),

            "assignment_type": forms.Select(),

            "difficulty": forms.Select(),

            "number_of_questions": forms.Select(),

            "requirements": forms.Textarea(
                attrs={
                    "placeholder": (
                        "Assignment ki additional requirements "
                        "detail mein likhein..."
                    ),
                    "rows": 6,
                }
            ),
        }