from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponse
from django.test import (
    Client,
    RequestFactory,
    TestCase,
)
from django.urls import resolve, reverse

from . import views
from .decorators import (
    admin_required,
    student_required,
    teacher_required,
)


User = get_user_model()


def protected_test_view(request):
    return HttpResponse(
        "Access granted",
        status=200,
    )


class UserModelTests(TestCase):
    def test_default_role_is_student(self):
        user = User.objects.create_user(
            username="default_student",
            password="TestPassword123!",
        )

        self.assertEqual(
            user.role,
            "student",
        )

    def test_user_string_representation(self):
        user = User.objects.create_user(
            username="faisal",
            password="TestPassword123!",
            role="teacher",
        )

        self.assertEqual(
            str(user),
            "faisal (teacher)",
        )


class AccountURLTests(TestCase):
    def test_home_url_uses_login_view(self):
        match = resolve(
            reverse("home")
        )

        self.assertEqual(
            match.func,
            views.login_view,
        )

    def test_student_dashboard_uses_protected_view(self):
        match = resolve(
            reverse("student_dashboard")
        )

        self.assertEqual(
            match.func,
            views.student_dashboard,
        )

    def test_teacher_dashboard_url(self):
        match = resolve(
            reverse("teacher_dashboard")
        )

        self.assertEqual(
            match.func,
            views.teacher_dashboard,
        )

    def test_admin_dashboard_url(self):
        match = resolve(
            reverse("admin_dashboard")
        )

        self.assertEqual(
            match.func,
            views.admin_dashboard,
        )


class RoleDecoratorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            username="student_test",
            password="TestPassword123!",
            role="student",
        )

        cls.teacher = User.objects.create_user(
            username="teacher_test",
            password="TestPassword123!",
            role="teacher",
        )

        cls.admin_user = User.objects.create_user(
            username="admin_test",
            password="TestPassword123!",
            role="admin",
        )

        cls.superuser = User.objects.create_superuser(
            username="superuser_test",
            email="superuser@example.com",
            password="TestPassword123!",
        )

    def setUp(self):
        self.factory = RequestFactory()

    def make_request(self, user):
        request = self.factory.get(
            "/protected/"
        )
        request.user = user
        return request

    def test_anonymous_user_is_redirected_to_login(self):
        decorators = (
            student_required,
            teacher_required,
            admin_required,
        )

        for decorator in decorators:
            with self.subTest(
                decorator=decorator
            ):
                request = self.make_request(
                    AnonymousUser()
                )

                response = decorator(
                    protected_test_view
                )(request)

                self.assertEqual(
                    response.status_code,
                    302,
                )

                self.assertIn(
                    "next=",
                    response.url,
                )

    def test_correct_roles_are_allowed(self):
        cases = (
            (
                self.student,
                student_required,
            ),
            (
                self.teacher,
                teacher_required,
            ),
            (
                self.admin_user,
                admin_required,
            ),
        )

        for user, decorator in cases:
            with self.subTest(
                username=user.username
            ):
                request = self.make_request(user)

                response = decorator(
                    protected_test_view
                )(request)

                self.assertEqual(
                    response.status_code,
                    200,
                )

                self.assertEqual(
                    response.content,
                    b"Access granted",
                )

    def test_wrong_role_returns_to_own_dashboard(self):
        cases = (
            (
                self.student,
                teacher_required,
                "student_dashboard",
            ),
            (
                self.teacher,
                student_required,
                "teacher_dashboard",
            ),
            (
                self.admin_user,
                teacher_required,
                "admin_dashboard",
            ),
        )

        for user, decorator, dashboard_name in cases:
            with self.subTest(
                username=user.username
            ):
                request = self.make_request(user)

                response = decorator(
                    protected_test_view
                )(request)

                self.assertEqual(
                    response.status_code,
                    302,
                )

                self.assertEqual(
                    response.url,
                    reverse(dashboard_name),
                )

    def test_superuser_can_access_admin_view(self):
        request = self.make_request(
            self.superuser
        )

        response = admin_required(
            protected_test_view
        )(request)

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_superuser_cannot_access_student_view(self):
        request = self.make_request(
            self.superuser
        )

        response = student_required(
            protected_test_view
        )(request)

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            response.url,
            reverse("admin_dashboard"),
        )

    def test_superuser_cannot_access_teacher_view(self):
        request = self.make_request(
            self.superuser
        )

        response = teacher_required(
            protected_test_view
        )(request)

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            response.url,
            reverse("admin_dashboard"),
        )


class LoginRoutingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "TestPassword123!"

        cls.student = User.objects.create_user(
            username="login_student",
            password=cls.password,
            role="student",
        )

        cls.teacher = User.objects.create_user(
            username="login_teacher",
            password=cls.password,
            role="teacher",
        )

        cls.admin_user = User.objects.create_user(
            username="login_admin",
            password=cls.password,
            role="admin",
        )

        cls.superuser = User.objects.create_superuser(
            username="login_superuser",
            email="admin@example.com",
            password=cls.password,
        )

    def setUp(self):
        self.client = Client()

    def login_user(self, username):
        return self.client.post(
            reverse("login"),
            {
                "username": username,
                "password": self.password,
            },
        )

    def test_student_login_redirects_to_student_dashboard(self):
        response = self.login_user(
            self.student.username
        )

        self.assertRedirects(
            response,
            reverse("student_dashboard"),
            fetch_redirect_response=False,
        )

    def test_teacher_login_redirects_to_teacher_dashboard(self):
        response = self.login_user(
            self.teacher.username
        )

        self.assertRedirects(
            response,
            reverse("teacher_dashboard"),
            fetch_redirect_response=False,
        )

    def test_admin_login_redirects_to_admin_dashboard(self):
        response = self.login_user(
            self.admin_user.username
        )

        self.assertRedirects(
            response,
            reverse("admin_dashboard"),
            fetch_redirect_response=False,
        )

    def test_superuser_login_redirects_to_django_admin(self):
        response = self.login_user(
            self.superuser.username
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            response.url,
            "/admin/",
        )

    def test_invalid_login_does_not_authenticate(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "wrong-user",
                "password": "wrong-password",
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertFalse(
            response.wsgi_request.user.is_authenticated
        )

    def test_logout_removes_authenticated_session(self):
        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("logout")
        )

        self.assertRedirects(
            response,
            reverse("login"),
            fetch_redirect_response=False,
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )


class DashboardAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            username="access_student",
            password="TestPassword123!",
            role="student",
        )

        cls.teacher = User.objects.create_user(
            username="access_teacher",
            password="TestPassword123!",
            role="teacher",
        )

        cls.admin_user = User.objects.create_user(
            username="access_admin",
            password="TestPassword123!",
            role="admin",
        )

    def setUp(self):
        self.client = Client()

    def test_anonymous_dashboard_access_is_blocked(self):
        dashboard_names = (
            "student_dashboard",
            "teacher_dashboard",
            "admin_dashboard",
        )

        for dashboard_name in dashboard_names:
            with self.subTest(
                dashboard=dashboard_name
            ):
                response = self.client.get(
                    reverse(dashboard_name)
                )

                self.assertEqual(
                    response.status_code,
                    302,
                )

                self.assertIn(
                    "next=",
                    response.url,
                )

    def test_student_cannot_access_teacher_dashboard(self):
        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("teacher_dashboard")
        )

        self.assertRedirects(
            response,
            reverse("student_dashboard"),
            fetch_redirect_response=False,
        )

    def test_teacher_cannot_access_student_dashboard(self):
        self.client.force_login(
            self.teacher
        )

        response = self.client.get(
            reverse("student_dashboard")
        )

        self.assertRedirects(
            response,
            reverse("teacher_dashboard"),
            fetch_redirect_response=False,
        )

    def test_student_cannot_access_admin_dashboard(self):
        self.client.force_login(
            self.student
        )

        response = self.client.get(
            reverse("admin_dashboard")
        )

        self.assertRedirects(
            response,
            reverse("student_dashboard"),
            fetch_redirect_response=False,
        )

    def test_teacher_cannot_access_admin_dashboard(self):
        self.client.force_login(
            self.teacher
        )

        response = self.client.get(
            reverse("admin_dashboard")
        )

        self.assertRedirects(
            response,
            reverse("teacher_dashboard"),
            fetch_redirect_response=False,
        )