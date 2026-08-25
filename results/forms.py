from django import forms
from .models import Result
from courses.models import Course


class ResultUploadForm(forms.ModelForm):
    class Meta:
        model = Result
        fields = [
            "student",
            "course",
            "total_marks",
            "obtained_marks",
            "published",
        ]

        widgets = {
            "student": forms.Select(attrs={
                "class": "form-control"
            }),
            "course": forms.Select(attrs={
                "class": "form-control"
            }),
            "total_marks": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
                "value": "100"
            }),
            "obtained_marks": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01"
            }),
            "published": forms.CheckboxInput(attrs={
                "class": "checkbox-input"
            }),
        }

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)

        if teacher:
            self.fields["course"].queryset = Course.objects.filter(
                teacher=teacher
            ).order_by("semester", "code")