from django import forms


class QuizGeneratorForm(forms.Form):

    subject = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter Subject"
        })
    )

    topic = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter Topic"
        })
    )

    difficulty = forms.ChoiceField(
        choices=[
            ("Easy", "Easy"),
            ("Medium", "Medium"),
            ("Hard", "Hard"),
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )

    number_of_questions = forms.ChoiceField(
        choices=[
            (5, "5"),
            (10, "10"),
            (20, "20"),
            (30, "30"),
            (50, "50"),
        ],
        widget=forms.Select(attrs={
            "class": "form-select"
        })
    )