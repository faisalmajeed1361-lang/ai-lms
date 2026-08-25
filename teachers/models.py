from django.db import models
from django.conf import settings


DEPARTMENT_CHOICES = (
    # ===== Computing =====
    ('CS', 'Computer Science'),
    ('SE', 'Software Engineering'),
    ('IT', 'Information Technology'),
    ('AI', 'Artificial Intelligence'),
    ('DS', 'Data Science'),
    ('ML', 'Machine Learning'),
    ('CY', 'Cyber Security'),
    ('CC', 'Cloud Computing'),
    ('CE', 'Computer Engineering'),

    # ===== Engineering =====

    ('CIVIL', 'Civil Engineering'),
    ('ME', 'Mechanical Engineering'),
    ('EE', 'Electrical Engineering'),
    ('ECE', 'Electronics Engineering'),
    ('CHE', 'Chemical Engineering'),
    ('PET', 'Petroleum Engineering'),
    ('AUTO', 'Automotive Engineering'),
    ('AERO', 'Aerospace Engineering'),
    ('IND', 'Industrial Engineering'),
    ('TEXT', 'Textile Engineering'),

    # ===== Business =====

    ('BBA', 'Business Administration'),
    ('MBA', 'Master of Business Administration'),
    ('ACC', 'Accounting'),
    ('FIN', 'Finance'),
    ('MKT', 'Marketing'),
    ('HRM', 'Human Resource Management'),
    ('SCM', 'Supply Chain Management'),

    # ===== Medical =====

    ('MBBS', 'MBBS'),
    ('BDS', 'Dental Surgery'),
    ('PHARM', 'Pharmacy'),
    ('NURS', 'Nursing'),
    ('DPT', 'Doctor of Physical Therapy'),
    ('MLS', 'Medical Laboratory Sciences'),

    # ===== Science =====

    ('PHY', 'Physics'),
    ('CHEM', 'Chemistry'),
    ('BIO', 'Biotechnology'),
    ('MATH', 'Mathematics'),
    ('STAT', 'Statistics'),
    ('ENV', 'Environmental Science'),

    # ===== Arts & Social =====

    ('ENG', 'English'),
    ('URDU', 'Urdu'),
    ('ISL', 'Islamic Studies'),
    ('PSY', 'Psychology'),
    ('SOC', 'Sociology'),
    ('POL', 'Political Science'),
    ('HIST', 'History'),
    ('GEO', 'Geography'),
    ('MEDIA', 'Media Studies'),

    # ===== Education =====

    ('EDU', 'Education'),
    ('ECE_EDU', 'Early Childhood Education'),

        # ===== Law =====

    ('LAW', 'Law'),

    # ===== Agriculture =====

    ('AGR', 'Agriculture'),
    ('HORT', 'Horticulture'),
    ('FOOD', 'Food Science'),

    # ===== Others =====

    ('ARCH', 'Architecture'),
    ('FASHION', 'Fashion Design'),
    ('GRAPHICS', 'Graphic Design'),
    ('INT', 'Interior Design'),
    ('TOUR', 'Tourism & Hospitality'),
)


class TeacherProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    teacher_id = models.CharField(max_length=20, unique=True, blank=True)

    department = models.CharField(
        max_length=30,
        choices=DEPARTMENT_CHOICES,
        default='CS'
    )

    designation = models.CharField(max_length=100, default="Lecturer")
    @property
    def institution(self):
     return self.user.institution

@property
def institution_name(self):
    if self.user.institution:
        return self.user.institution.name

    return ""
    def save(self, *args, **kwargs):
        if not self.teacher_id:
            last_teacher = TeacherProfile.objects.order_by('-id').first()
            next_id = 1 if not last_teacher else last_teacher.id + 1
            self.teacher_id = f"TCH2026{next_id:04d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.teacher_id} - {self.user.username}"