from django.contrib import admin
from .models import TeacherProfile


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ('teacher_id', 'user', 'department', 'designation')
    search_fields = ('teacher_id', 'user__username', 'department')
    list_filter = ('department', 'designation')