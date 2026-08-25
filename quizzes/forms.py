from django import forms

from courses.models import (
    Course,
    LearningConcept,
)

from .models import (
    Quiz,
    QuizQuestion,
)


# ============================================================
# Quiz Creation Form
# ============================================================

class QuizCreateForm(forms.ModelForm):

    class Meta:
        model = Quiz

        fields = (
            "course",
            "title",
            "duration_minutes",
            "total_marks",
            "status",
        )

        widgets = {
            "course": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),

            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter quiz title",
                }
            ),

            "duration_minutes": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                    "placeholder": (
                        "Enter quiz duration in minutes"
                    ),
                }
            ),

            "total_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                    "placeholder": "Enter total marks",
                }
            ),

            "status": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),
        }

    def __init__(
        self,
        *args,
        teacher=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        # Initially course list empty rakhein.
        self.fields["course"].queryset = (
            Course.objects.none()
        )

        # Teacher ko sirf apne assigned courses
        # ke quizzes create karne dein.
        if teacher is not None:
            self.fields["course"].queryset = (
                Course.objects
                .filter(teacher=teacher)
                .order_by(
                    "code",
                    "title",
                )
            )

    def clean_duration_minutes(self):
        duration = self.cleaned_data.get(
            "duration_minutes"
        )

        if duration is None:
            raise forms.ValidationError(
                "Quiz duration is required."
            )

        if duration < 1:
            raise forms.ValidationError(
                "Duration must be at least 1 minute."
            )

        return duration

    def clean_total_marks(self):
        total_marks = self.cleaned_data.get(
            "total_marks"
        )

        if total_marks is None:
            raise forms.ValidationError(
                "Total marks are required."
            )

        if total_marks < 1:
            raise forms.ValidationError(
                "Total marks must be at least 1."
            )

        return total_marks


# ============================================================
# Quiz Question Form
# ============================================================

class QuizQuestionForm(forms.ModelForm):

    class Meta:
        model = QuizQuestion

        fields = (
            "question_type",
            "concept",
            "question",
            "option_a",
            "option_b",
            "option_c",
            "option_d",
            "correct_answer",
            "model_answer",
            "grading_rubric",
            "marks",
            "difficulty",
            "answer_explanation",
            "is_ai_generated",
        )

        widgets = {
            # Question type
            "question_type": forms.Select(
                attrs={
                    "class": "form-control",
                    "id": "id_question_type",
                }
            ),

            # Learning concept
            "concept": forms.Select(
                attrs={
                    "class": "form-control",
                    "id": "id_concept",
                }
            ),

            # Main question
            "question": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": (
                        "Enter the quiz question"
                    ),
                }
            ),

            # MCQ option A
            "option_a": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter option A",
                }
            ),

            # MCQ option B
            "option_b": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter option B",
                }
            ),

            # MCQ option C
            "option_c": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter option C",
                }
            ),

            # MCQ option D
            "option_d": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter option D",
                }
            ),

            # Correct answer
            "correct_answer": forms.Select(
                attrs={
                    "class": "form-control",
                    "id": "id_correct_answer",
                }
            ),

            # Model answer
            "model_answer": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Enter the expected or model answer"
                    ),
                }
            ),

            # Marking rubric
            "grading_rubric": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Enter marking criteria for "
                        "this question"
                    ),
                }
            ),

            # Question marks
            "marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                    "placeholder": "Enter question marks",
                }
            ),

            # Difficulty
            "difficulty": forms.Select(
                attrs={
                    "class": "form-control",
                }
            ),

            # Explanation used by ALI
            "answer_explanation": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Explain why this answer is correct"
                    ),
                }
            ),

            # AI-generated checkbox
            "is_ai_generated": (
                forms.CheckboxInput(
                    attrs={
                        "id": "id_is_ai_generated",
                    }
                )
            ),
        }

    def __init__(
        self,
        *args,
        quiz=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.quiz = quiz

        # ----------------------------------------------------
        # Basic field settings
        # ----------------------------------------------------

        self.fields["concept"].required = False
        self.fields["option_a"].required = False
        self.fields["option_b"].required = False
        self.fields["option_c"].required = False
        self.fields["option_d"].required = False
        self.fields["correct_answer"].required = False
        self.fields["model_answer"].required = False
        self.fields["grading_rubric"].required = False
        self.fields["answer_explanation"].required = False
        self.fields["is_ai_generated"].required = False

        # ----------------------------------------------------
        # Concept queryset
        # ----------------------------------------------------

        self.fields["concept"].queryset = (
            LearningConcept.objects
            .all()
            .order_by("name")
        )

        # Agar LearningConcept model CourseModule aur
        # CourseTopic architecture use karta hai, to
        # selected quiz course ke concepts filter honge.
        if quiz is not None:
            try:
                self.fields["concept"].queryset = (
                    LearningConcept.objects
                    .filter(
                        topic__module__course=(
                            quiz.course
                        )
                    )
                    .order_by("name")
                )

            except Exception:
                # Model relation different hone par form
                # crash nahi karega. Tamam concepts show
                # ho jayenge.
                self.fields["concept"].queryset = (
                    LearningConcept.objects
                    .all()
                    .order_by("name")
                )

        # ----------------------------------------------------
        # Determine current question type
        # ----------------------------------------------------

        if self.is_bound:
            current_question_type = (
                self.data.get(
                    "question_type",
                    "mcq",
                )
            )

        elif self.instance and self.instance.pk:
            current_question_type = (
                self.instance.question_type
            )

        else:
            current_question_type = (
                self.initial.get(
                    "question_type",
                    "mcq",
                )
            )

        # ----------------------------------------------------
        # Correct-answer choices
        # ----------------------------------------------------

        if current_question_type == "true_false":

            self.fields[
                "correct_answer"
            ].choices = (
                (
                    "",
                    "Select correct answer",
                ),
                (
                    "A",
                    "A) True",
                ),
                (
                    "B",
                    "B) False",
                ),
            )

        else:

            self.fields[
                "correct_answer"
            ].choices = (
                (
                    "",
                    "Select correct answer",
                ),
                (
                    "A",
                    "Option A",
                ),
                (
                    "B",
                    "Option B",
                ),
                (
                    "C",
                    "Option C",
                ),
                (
                    "D",
                    "Option D",
                ),
            )

    # ========================================================
    # Validate Marks
    # ========================================================

    def clean_marks(self):
        marks = self.cleaned_data.get(
            "marks"
        )

        if marks is None:
            raise forms.ValidationError(
                "Question marks are required."
            )

        if marks < 1:
            raise forms.ValidationError(
                "Question marks must be at least 1."
            )

        return marks

    # ========================================================
    # Complete Question Validation
    # ========================================================

    def clean(self):
        cleaned_data = super().clean()

        question_type = cleaned_data.get(
            "question_type"
        )

        question = cleaned_data.get(
            "question"
        )

        correct_answer = cleaned_data.get(
            "correct_answer"
        )

        marks = cleaned_data.get(
            "marks"
        )

        # Main question required.
        if not question:
            self.add_error(
                "question",
                "Question text is required.",
            )

        # Question marks cannot exceed quiz marks.
        if (
            self.quiz is not None
            and marks is not None
            and marks > self.quiz.total_marks
        ):
            self.add_error(
                "marks",
                (
                    "Question marks cannot exceed "
                    f"quiz total marks "
                    f"({self.quiz.total_marks})."
                ),
            )

        # ----------------------------------------------------
        # Multiple Choice Question
        # ----------------------------------------------------

        if question_type == "mcq":

            required_options = (
                "option_a",
                "option_b",
                "option_c",
                "option_d",
            )

            for field_name in required_options:

                option_value = cleaned_data.get(
                    field_name
                )

                if not option_value:
                    self.add_error(
                        field_name,
                        (
                            "This option is required "
                            "for an MCQ."
                        ),
                    )

            if correct_answer not in {
                "A",
                "B",
                "C",
                "D",
            }:
                self.add_error(
                    "correct_answer",
                    (
                        "Select the correct answer "
                        "for this MCQ."
                    ),
                )

            # Written fields clear karein.
            cleaned_data["model_answer"] = ""
            cleaned_data["grading_rubric"] = ""

        # ----------------------------------------------------
        # True / False Question
        # ----------------------------------------------------

        elif question_type == "true_false":

            # Teacher ko options manually enter
            # karne ki zarurat nahi.
            cleaned_data["option_a"] = "True"
            cleaned_data["option_b"] = "False"
            cleaned_data["option_c"] = ""
            cleaned_data["option_d"] = ""

            if correct_answer not in {
                "A",
                "B",
            }:
                self.add_error(
                    "correct_answer",
                    (
                        "Select A) True or "
                        "B) False."
                    ),
                )

            cleaned_data["model_answer"] = ""
            cleaned_data["grading_rubric"] = ""

        # ----------------------------------------------------
        # Short Answer
        # Long Answer / Theory
        # Numerical Question
        # ----------------------------------------------------

        elif question_type in {
            "short_answer",
            "long_answer",
            "numerical",
        }:

            # Objective question data clear karein.
            cleaned_data["option_a"] = ""
            cleaned_data["option_b"] = ""
            cleaned_data["option_c"] = ""
            cleaned_data["option_d"] = ""
            cleaned_data["correct_answer"] = ""

            model_answer = cleaned_data.get(
                "model_answer"
            )

            if not model_answer:
                self.add_error(
                    "model_answer",
                    (
                        "Model answer is required "
                        "for written or numerical "
                        "questions."
                    ),
                )

            # Long/theory questions ke liye rubric required.
            if (
                question_type == "long_answer"
                and not cleaned_data.get(
                    "grading_rubric"
                )
            ):
                self.add_error(
                    "grading_rubric",
                    (
                        "Marking rubric is required "
                        "for a long-answer question."
                    ),
                )

        # ----------------------------------------------------
        # File Upload Question
        # ----------------------------------------------------

        elif question_type == "file_upload":

            cleaned_data["option_a"] = ""
            cleaned_data["option_b"] = ""
            cleaned_data["option_c"] = ""
            cleaned_data["option_d"] = ""
            cleaned_data["correct_answer"] = ""
            cleaned_data["model_answer"] = ""

            if not cleaned_data.get(
                "grading_rubric"
            ):
                self.add_error(
                    "grading_rubric",
                    (
                        "Marking rubric is required "
                        "for a file-upload question."
                    ),
                )

        else:
            self.add_error(
                "question_type",
                "Select a valid question type.",
            )

        return cleaned_data

    # ========================================================
    # Save Question
    # ========================================================

    def save(self, commit=True):
        question = super().save(
            commit=False
        )

        question_type = self.cleaned_data.get(
            "question_type"
        )

        # ----------------------------------------------------
        # True / False fixed values
        # ----------------------------------------------------

        if question_type == "true_false":
            question.option_a = "True"
            question.option_b = "False"
            question.option_c = ""
            question.option_d = ""
            question.model_answer = ""
            question.grading_rubric = ""

        # ----------------------------------------------------
        # MCQ
        # ----------------------------------------------------

        elif question_type == "mcq":
            question.model_answer = ""
            question.grading_rubric = ""

        # ----------------------------------------------------
        # Written and file questions
        # ----------------------------------------------------

        elif question_type in {
            "short_answer",
            "long_answer",
            "numerical",
            "file_upload",
        }:
            question.option_a = ""
            question.option_b = ""
            question.option_c = ""
            question.option_d = ""
            question.correct_answer = ""

        if commit:
            question.save()

        return question