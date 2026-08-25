from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .forms import AIAssignmentGeneratorForm
from .models import AIAssignment


@login_required
def assignment_home(request):

    generated_assignment = None

    if request.method == "POST":

        # POST data ke sath bound form.
        # Is wajah se entered values remove nahi hongi.
        form = AIAssignmentGeneratorForm(request.POST)

        if form.is_valid():

            subject = form.cleaned_data["subject"]
            topic = form.cleaned_data["topic"]

            assignment_type = form.cleaned_data[
                "assignment_type"
            ]

            difficulty = form.cleaned_data[
                "difficulty"
            ]

            number_of_questions = form.cleaned_data[
                "number_of_questions"
            ]

            requirements = form.cleaned_data.get(
                "requirements",
                "",
            )

            generated_assignment = f"""
ASSIGNMENT

Subject: {subject}
Topic: {topic}
Assignment Type: {assignment_type}
Difficulty: {difficulty}
Number of Questions: {number_of_questions}

Additional Requirements:
{requirements if requirements else "No additional requirements provided."}

Questions:

1. Write the first question about {topic}.

2. Explain the important concepts of {topic}.

3. Discuss the practical application of {topic}.

4. Write a detailed note about {topic}.

5. Provide an example related to {topic}.
""".strip()

            AIAssignment.objects.create(
                user=request.user,
                subject=subject,
                topic=topic,
                assignment_type=assignment_type,
                difficulty=difficulty,
                number_of_questions=number_of_questions,
                requirements=requirements,
                generated_assignment=generated_assignment,
            )

    else:
        form = AIAssignmentGeneratorForm()

    recent_assignments = AIAssignment.objects.filter(
        user=request.user
    ).order_by("-created_at")[:10]

    context = {
        "form": form,
        "recent_assignments": recent_assignments,
        "generated_assignment": generated_assignment,
    }

    return render(
        request,
        "ai_assignment/assignment_home.html",
        context,
    )