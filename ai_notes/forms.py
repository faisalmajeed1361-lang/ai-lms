from django import forms

from .models import AINote


class AINoteGeneratorForm(forms.Form):
    subject = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter Subject",
                "class": "form-control",
            }
        ),
    )

    topic = forms.CharField(
        max_length=250,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter Topic",
                "class": "form-control",
            }
        ),
    )

    note_length = forms.ChoiceField(
        choices=AINote.LENGTH_CHOICES,
        initial="medium",
        widget=forms.Select(
            attrs={
                "class": "form-control",
            }
        ),
    )