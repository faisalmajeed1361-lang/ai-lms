from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .forms import AINoteGeneratorForm


@login_required
def notes_home(request):

    generated_notes = None

    if request.method == "POST":

        form = AINoteGeneratorForm(request.POST)

        if form.is_valid():

            subject = form.cleaned_data["subject"]
            topic = form.cleaned_data["topic"]

            # Sahi field name: note_length
            note_length = form.cleaned_data["note_length"]

            generated_notes = f"""
AI GENERATED NOTES

Subject: {subject}

Topic: {topic}

Notes Length: {note_length}

Introduction:
{topic} is an important topic of {subject}.

Main Concepts:
1. Definition and basic concept of {topic}.
2. Important features of {topic}.
3. Practical applications of {topic}.
4. Advantages and limitations of {topic}.
5. Examples related to {topic}.

Summary:
These notes explain the main concepts of {topic} in a clear and organized way.
""".strip()

    else:

        form = AINoteGeneratorForm()

    context = {
        "form": form,
        "recent_notes": [],
        "generated_notes": generated_notes,
    }

    return render(
        request,
        "ai_notes/notes_home.html",
        context,
    )