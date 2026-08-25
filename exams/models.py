from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from courses.models import Course
from students.models import StudentProfile


class GradePolicy(models.Model):
    """Institution ya department ka reusable grade scale."""

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="grade_policies",
    )

    name = models.CharField(
        max_length=120,
        help_text="Example: University Undergraduate Scale",
    )

    department = models.CharField(
        max_length=120,
        blank=True,
        default="",
        help_text="Blank ka matlab institution-wide policy.",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "institution__name",
            "department",
            "name",
        )
        constraints = [
            models.UniqueConstraint(
                fields=(
                    "institution",
                    "department",
                    "name",
                ),
                name="unique_grade_policy_per_institution_department",
            ),
        ]

    def grade_for_percentage(self, percentage):
        """Highest matching rule ka grade aur grade point return kare."""

        rule = self.rules.filter(
            minimum_percentage__lte=percentage,
        ).order_by(
            "-minimum_percentage",
        ).first()

        if rule:
            return rule.grade, rule.grade_point

        return "F", 0

    def __str__(self):
        department_text = (
            f" - {self.department}"
            if self.department
            else ""
        )

        return (
            f"{self.institution.name} - {self.name}"
            f"{department_text}"
        )


class GradeRule(models.Model):
    """Ek GradePolicy ki single percentage-to-grade rule."""

    policy = models.ForeignKey(
        GradePolicy,
        on_delete=models.CASCADE,
        related_name="rules",
    )

    grade = models.CharField(
        max_length=10,
        help_text="Example: A, A-, B+ ya Pass",
    )

    minimum_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    grade_point = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        ordering = (
            "-minimum_percentage",
        )
        constraints = [
            models.UniqueConstraint(
                fields=(
                    "policy",
                    "minimum_percentage",
                ),
                name="unique_minimum_percentage_per_grade_policy",
            ),
        ]

    def clean(self):
        super().clean()

        if self.minimum_percentage > 100:
            raise ValidationError(
                {
                    "minimum_percentage": (
                        "Minimum percentage 100 se zyada nahi ho sakti."
                    ),
                }
            )

    def __str__(self):
        return (
            f"{self.policy.name}: {self.grade} "
            f"({self.minimum_percentage}%+)"
        )


class Exam(models.Model):
    EXAM_TYPE_CHOICES = (
        ("monthly", "Monthly Test"),
        ("midterm", "Midterm"),
        ("final", "Final Exam"),
    )

    STATUS_CHOICES = (
        ("draft", "Draft"),
        ("scheduled", "Date Sheet Published"),
        ("marks_entry", "Marks Entry Open"),
        ("review", "Awaiting Admin Approval"),
        ("published", "Results Published"),
    )

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.PROTECT,
        related_name="exams",
    )

    grade_policy = models.ForeignKey(
        GradePolicy,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="exams",
        help_text=(
            "Blank rehne par existing default AI LMS grade scale use hogi."
        ),
    )

    title = models.CharField(max_length=160)

    exam_type = models.CharField(
        max_length=20,
        choices=EXAM_TYPE_CHOICES,
    )

    academic_session = models.CharField(
        max_length=60,
        help_text="Example: Summer 2026 or 2026-2027",
    )

    semester = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Leave blank for institution-wide or school exams.",
    )

    start_date = models.DateField()
    end_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_exams",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-start_date", "title")
        constraints = [
            models.UniqueConstraint(
                fields=(
                    "institution",
                    "exam_type",
                    "academic_session",
                    "semester",
                ),
                name="unique_exam_per_term_session_semester",
            ),
        ]

    def clean(self):
        super().clean()

        if self.grade_policy_id:
            if self.grade_policy.institution_id != self.institution_id:
                raise ValidationError(
                    {
                        "grade_policy": (
                            "Grade policy aur exam ki institution same honi chahiye."
                        ),
                    }
                )

        if self.end_date and self.start_date:
            if self.end_date < self.start_date:
                raise ValidationError(
                    {
                        "end_date": (
                            "End date start date se pehle nahi ho sakti."
                        ),
                    }
                )

    def __str__(self):
        semester_text = (
            f" - Semester {self.semester}"
            if self.semester
            else ""
        )

        return (
            f"{self.title} - {self.academic_session}"
            f"{semester_text}"
        )


class ExamSubject(models.Model):
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name="subjects",
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="exam_subjects",
    )

    exam_date = models.DateField()

    start_time = models.TimeField()
    end_time = models.TimeField()

    room = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    theory_max_marks = models.PositiveIntegerField(
        default=100,
        validators=[MinValueValidator(0)],
    )

    practical_max_marks = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
    )

    passing_marks = models.PositiveIntegerField(
        default=50,
        validators=[MinValueValidator(1)],
    )

    marks_locked = models.BooleanField(
        default=False,
        help_text="Teacher marks submit karne ke baad lock hotay hain.",
    )

    marks_approved = models.BooleanField(
        default=False,
        help_text="Admin marks review karke approve karega.",
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_exam_subjects",
    )

    approved_at = models.DateTimeField(null=True, blank=True)

    results_published = models.BooleanField(
        default=False,
        help_text="Approved subject result student ko show karne ke liye publish hoga.",
    )

    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="published_exam_subjects",
    )

    published_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("exam_date", "start_time", "course__code")
        constraints = [
            models.UniqueConstraint(
                fields=("exam", "course"),
                name="unique_exam_subject_course",
            ),
        ]

    @property
    def total_max_marks(self):
        return self.theory_max_marks + self.practical_max_marks

    def clean(self):
        super().clean()

        if self.exam_id and self.course_id:
            if self.course.institution_id != self.exam.institution_id:
                raise ValidationError(
                    {
                        "course": (
                            "Course aur exam ki institution same honi chahiye."
                        ),
                    }
                )

        if self.end_time and self.start_time:
            if self.end_time <= self.start_time:
                raise ValidationError(
                    {
                        "end_time": (
                            "End time start time se baad honi chahiye."
                        ),
                    }
                )

        if self.exam_id and self.exam_date:
            if (
                self.exam_date < self.exam.start_date
                or self.exam_date > self.exam.end_date
            ):
                raise ValidationError(
                    {
                        "exam_date": (
                            "Subject exam date overall exam dates ke andar honi chahiye."
                        ),
                    }
                )

        if self.passing_marks > self.total_max_marks:
            raise ValidationError(
                {
                    "passing_marks": (
                        "Passing marks total maximum marks se zyada nahi ho sakte."
                    ),
                }
            )

    def __str__(self):
        return f"{self.exam.title} - {self.course.code}"


class ExamMark(models.Model):
    """Theory aur practical marks for one student in one exam subject."""

    exam_subject = models.ForeignKey(
        ExamSubject,
        on_delete=models.CASCADE,
        related_name="marks",
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="exam_marks",
    )

    theory_marks = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    practical_marks = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    is_absent = models.BooleanField(default=False)

    entered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="entered_exam_marks",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("student__student_id",)
        constraints = [
            models.UniqueConstraint(
                fields=("exam_subject", "student"),
                name="unique_exam_mark_per_student_subject",
            ),
        ]

    @property
    def total_obtained_marks(self):
        if self.is_absent:
            return 0
        return self.theory_marks + self.practical_marks

    @property
    def percentage(self):
        total = self.exam_subject.total_max_marks
        if not total:
            return 0
        return round((float(self.total_obtained_marks) / total) * 100, 2)

    @property
    def is_passed(self):
        return not self.is_absent and (
            self.total_obtained_marks >= self.exam_subject.passing_marks
        )

    def clean(self):
        super().clean()

        if self.theory_marks > self.exam_subject.theory_max_marks:
            raise ValidationError(
                {
                    "theory_marks": (
                        "Theory marks maximum theory marks se zyada nahi ho sakte."
                    ),
                }
            )

        if self.practical_marks > self.exam_subject.practical_max_marks:
            raise ValidationError(
                {
                    "practical_marks": (
                        "Practical marks maximum practical marks se zyada nahi ho sakte."
                    ),
                }
            )

        if self.is_absent and (
            self.theory_marks != 0 or self.practical_marks != 0
        ):
            raise ValidationError(
                "Absent student ke theory aur practical marks zero honge."
            )

    def __str__(self):
        return (
            f"{self.exam_subject.exam.title} - "
            f"{self.exam_subject.course.code} - "
            f"{self.student.student_id}"
        )


class ExamAttendance(models.Model):
    """Exam day attendance for one student in one exam subject."""

    STATUS_CHOICES = (
        ("present", "Present"),
        ("absent", "Absent"),
    )

    exam_subject = models.ForeignKey(
        ExamSubject,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="exam_attendance_records",
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="present",
    )

    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_exam_attendance",
    )

    marked_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("student__student_id",)
        constraints = [
            models.UniqueConstraint(
                fields=("exam_subject", "student"),
                name="unique_exam_attendance_per_student_subject",
            ),
        ]

    def __str__(self):
        return (
            f"{self.exam_subject.course.code} - "
            f"{self.student.student_id} - {self.get_status_display()}"
        )


class ExamRollNumberSlip(models.Model):
    """
    Admin-generated roll number slip.
    Ye sirf exams ke liye use hogi.
    Student Identity Card is se separate banega.
    """

    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name="roll_number_slips",
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="exam_roll_number_slips",
    )

    roll_number = models.CharField(
        max_length=40,
    )

    seat_number = models.CharField(
        max_length=40,
        blank=True,
        default="",
    )

    is_active = models.BooleanField(
        default=True,
        help_text=(
            "Inactive slip student ko download nahi hogi."
        ),
    )

    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issued_exam_roll_number_slips",
    )

    issued_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "-exam__start_date",
            "student__student_id",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "exam",
                    "student",
                ),
                name="unique_exam_roll_number_slip_per_student",
            ),
            models.UniqueConstraint(
                fields=(
                    "exam",
                    "roll_number",
                ),
                name="unique_exam_roll_number_slip_roll_number",
            ),
        ]

    def clean(self):
        super().clean()

        if self.exam_id and self.student_id:
            if (
                self.exam.institution_id
                != self.student.user.institution_id
            ):
                raise ValidationError(
                    {
                        "student": (
                            "Student aur exam same institution "
                            "ke hone chahiye."
                        ),
                    }
                )

    def __str__(self):
        return (
            f"{self.exam.title} - "
            f"{self.student.student_id} - "
            f"{self.roll_number}"
        )


class RecheckingRequest(models.Model):
    """Student ki published result ke against rechecking request."""

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("under_review", "Under Review"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    )

    exam_mark = models.ForeignKey(
        ExamMark,
        on_delete=models.CASCADE,
        related_name="rechecking_requests",
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="rechecking_requests",
    )

    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        db_index=True,
    )

    admin_remarks = models.TextField(blank=True, default="")

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_rechecking_requests",
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("exam_mark", "student"),
                name="unique_rechecking_request_per_exam_mark_student",
            ),
        ]

    def clean(self):
        super().clean()

        if self.exam_mark_id and self.student_id:
            if self.exam_mark.student_id != self.student_id:
                raise ValidationError(
                    "Student sirf apne result ki rechecking request kar sakta hai."
                )

            if not self.exam_mark.exam_subject.results_published:
                raise ValidationError(
                    "Rechecking sirf published result ke liye request ho sakti hai."
                )

    def __str__(self):
        return (
            f"{self.exam_mark.student.student_id} - "
            f"{self.exam_mark.exam_subject.course.code} - {self.status}"
        )

class ExamInvigilationDuty(models.Model):
    """
    Exam room duty assignment.

    Ek exam subject par multiple invigilators assign ho sakte hain,
    lekin ek hi teacher ko same subject par duplicate duty nahi milegi.
    """

    DUTY_ROLE_CHOICES = (
        ("chief", "Chief Invigilator"),
        ("assistant", "Assistant Invigilator"),
    )

    exam_subject = models.ForeignKey(
        ExamSubject,
        on_delete=models.CASCADE,
        related_name="invigilation_duties",
    )

    invigilator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="exam_invigilation_duties",
        limit_choices_to={
            "role": "teacher",
        },
    )

    duty_role = models.CharField(
        max_length=20,
        choices=DUTY_ROLE_CHOICES,
        default="assistant",
    )

    room = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text=(
            "Blank rehne par date sheet ka room automatically use hoga."
        ),
    )

    reporting_time = models.TimeField(
        null=True,
        blank=True,
        help_text=(
            "Example: Exam 09:00 AM ho to teacher reporting "
            "08:30 AM set ki ja sakti hai."
        ),
    )

    notes = models.TextField(
        blank=True,
        default="",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_exam_invigilation_duties",
    )

    assigned_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = (
            "exam_subject__exam_date",
            "exam_subject__start_time",
            "room",
            "duty_role",
        )

        constraints = [
            models.UniqueConstraint(
                fields=(
                    "exam_subject",
                    "invigilator",
                ),
                name="unique_invigilator_per_exam_subject",
            ),
        ]

        verbose_name = "Exam Invigilation Duty"
        verbose_name_plural = "Exam Invigilation Duties"

    def clean(self):
        super().clean()

        if not self.exam_subject_id:
            return

        if not self.invigilator_id:
            return

        if self.invigilator.role != "teacher":
            raise ValidationError(
                {
                    "invigilator": (
                        "Sirf teacher role wala user invigilator "
                        "assign ho sakta hai."
                    ),
                }
            )

        exam_institution = self.exam_subject.exam.institution
        teacher_institution_id = self.invigilator.institution_id

        if teacher_institution_id != exam_institution.id:
            raise ValidationError(
                {
                    "invigilator": (
                        "Invigilator aur exam ki institution "
                        "same honi chahiye."
                    ),
                }
            )

        invigilator_name = (
            self.invigilator.get_full_name()
            or self.invigilator.username
        )

        conflicting_duties = (
            ExamInvigilationDuty.objects
            .filter(
                invigilator=self.invigilator,
                is_active=True,
                exam_subject__exam_date=self.exam_subject.exam_date,
            )
            .exclude(
                pk=self.pk,
            )
            .select_related(
                "exam_subject",
            )
        )

        for duty in conflicting_duties:
            existing_subject = duty.exam_subject

            has_time_overlap = (
                self.exam_subject.start_time
                < existing_subject.end_time
                and self.exam_subject.end_time
                > existing_subject.start_time
            )

            if has_time_overlap:
                raise ValidationError(
                    {
                        "invigilator": (
                            f"{invigilator_name} ki "
                            f"{existing_subject.exam_date} ko "
                            f"{existing_subject.start_time} se "
                            f"{existing_subject.end_time} tak "
                            f"already exam duty assigned hai."
                        ),
                    }
                )

    def save(self, *args, **kwargs):
        """
        Agar admin room blank chhor de to date sheet wala room use hoga.
        """

        if not self.room and self.exam_subject_id:
            self.room = self.exam_subject.room

        self.full_clean()

        super().save(
            *args,
            **kwargs,
        )

    def __str__(self):
        return (
            f"{self.exam_subject.exam.title} | "
            f"{self.exam_subject.course.code} | "
            f"{self.room} | "
            f"{self.invigilator.username}"
        )


class ExamAuditLog(models.Model):
    """Examination workflow ki tamper-resistant activity history."""

    ACTION_CHOICES = (
        ("marks_saved", "Draft Marks Saved"),
        ("marks_imported", "Marks Imported from CSV"),
        ("marks_submitted", "Marks Submitted and Locked"),
        ("marks_approved", "Marks Approved"),
        ("results_published", "Results Published"),
    )

    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )

    exam_subject = models.ForeignKey(
        ExamSubject,
        on_delete=models.CASCADE,
        related_name="audit_logs",
        null=True,
        blank=True,
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="exam_audit_logs",
        null=True,
        blank=True,
    )

    action = models.CharField(
        max_length=30,
        choices=ACTION_CHOICES,
        db_index=True,
    )

    details = models.JSONField(
        default=dict,
        blank=True,
        help_text="Action ka extra context, for example source aur marks count.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )

    class Meta:
        ordering = (
            "-created_at",
        )
        indexes = [
            models.Index(
                fields=(
                    "exam",
                    "created_at",
                ),
                name="exam_audit_log_exam_date_idx",
            ),
        ]

    def __str__(self):
        actor_name = (
            self.actor.username
            if self.actor
            else "System"
        )

        return (
            f"{self.exam.title} - "
            f"{self.get_action_display()} - "
            f"{actor_name}"
        )