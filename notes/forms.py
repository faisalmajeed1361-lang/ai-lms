from django import forms
from .models import Note


class NoteUploadForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["course", "title", "file"]

        widgets = {
            "course": forms.Select(attrs={"class": "form-control"}),
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter note title"
            }),
            "file": forms.FileInput(attrs={"class": "form-control"}),
        }