from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

from .models import Note
from .forms import NoteUploadForm
from courses.models import Course


def course_notes(request, course_id):
    notes = Note.objects.filter(course_id=course_id)

    return render(request, "notes/course_notes.html", {
        "notes": notes
    })


@login_required
def upload_note(request):
    teacher_courses = Course.objects.filter(teacher=request.user)

    if request.method == "POST":
        form = NoteUploadForm(request.POST, request.FILES)

        # Important: POST form mein bhi queryset set karna zaroori hai
        form.fields["course"].queryset = teacher_courses

        if form.is_valid():
            note = form.save(commit=False)
            note.uploaded_by = request.user
            note.save()
            return redirect("teacher_dashboard")

    else:
        form = NoteUploadForm()

        # Important: GET form mein dropdown ke liye teacher courses
        form.fields["course"].queryset = teacher_courses

    return render(request, "notes/upload_note.html", {
        "form": form
    })