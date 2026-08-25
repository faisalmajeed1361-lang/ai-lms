from django import forms

from .models import AICode


class AICodeGeneratorForm(forms.Form):

    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter Project or Task Title",
            }
        ),
    )

    programming_language = forms.ChoiceField(
        choices=AICode.LANGUAGE_CHOICES,
        initial="python",
    )

    mode = forms.ChoiceField(
        choices=AICode.MODE_CHOICES,
        initial="generate",
    )

    prompt = forms.CharField(
        widget=forms.Textarea(
            attrs={
                "placeholder": "Describe what code you want to generate...",
                "rows": 8,
            }
        ),
    )