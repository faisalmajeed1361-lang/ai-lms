from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from courses.models import Course

@login_required
def my_courses(request):

    courses = Course.objects.filter(
        teacher=request.user
    )

    return render(
        request,
        "teacher/my_courses.html",
        {
            "courses": courses
        }
    )