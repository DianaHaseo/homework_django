from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from users.forms import UserLoginForm, UserRegistrationForm


User = get_user_model()


class UserModelTest(TestCase):
    """Тестирование пользовательской модели."""

    def test_user_login_field_is_email(self):
        self.assertEqual(
            User.USERNAME_FIELD,
            "email",
        )

    def test_user_required_fields(self):
        self.assertEqual(
            User.REQUIRED_FIELDS,
            [],
        )

    def test_create_user(self):
        user = User.objects.create_user(
            email="TEST@example.com",
            password="StrongPass!2026",
        )

        self.assertEqual(
            user.email,
            "TEST@example.com",
        )
        self.assertTrue(
            user.check_password("StrongPass!2026"),
        )
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_user_without_email(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(
                email="",
                password="StrongPass!2026",
            )

    def test_create_superuser(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="StrongPass!2026",
        )

        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_user_str(self):
        user = User.objects.create_user(
            email="test@example.com",
            password="StrongPass!2026",
        )

        self.assertEqual(
            str(user),
            "test@example.com",
        )


class UserRegistrationFormTest(TestCase):
    """Тестирование формы регистрации."""

    def get_form_data(self, **kwargs):
        data = {
            "email": "newuser@example.com",
            "password1": "StrongPass!2026",
            "password2": "StrongPass!2026",
            "phone": "+79990000000",
            "country": "Россия",
        }
        data.update(kwargs)
        return data

    def test_valid_registration_form(self):
        form = UserRegistrationForm(
            data=self.get_form_data(),
        )

        self.assertTrue(form.is_valid())

    def test_registration_form_password_mismatch(self):
        form = UserRegistrationForm(
            data=self.get_form_data(
                password2="AnotherPass!2026",
            ),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)

    def test_registration_form_duplicate_email(self):
        User.objects.create_user(
            email="existing@example.com",
            password="StrongPass!2026",
        )

        form = UserRegistrationForm(
            data=self.get_form_data(
                email="existing@example.com",
            ),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)


class UserLoginFormTest(TestCase):
    """Тестирование формы входа."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com",
            password="StrongPass!2026",
        )

    def test_login_form_has_required_fields(self):
        form = UserLoginForm()

        self.assertIn("username", form.fields)
        self.assertIn("password", form.fields)

    def test_login_form_valid(self):
        form = UserLoginForm(
            data={
                "username": "test@example.com",
                "password": "StrongPass!2026",
            }
        )

        self.assertTrue(form.is_valid())


class UserViewsTest(TestCase):
    """Тестирование представлений пользователей."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com",
            password="StrongPass!2026",
        )

    def test_registration_page(self):
        response = self.client.get(
            reverse("register"),
        )

        self.assertEqual(response.status_code, 200)

    def test_login_page(self):
        response = self.client.get(
            reverse("login"),
        )

        self.assertEqual(response.status_code, 200)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
    def test_user_registration(self):
        response = self.client.post(
            reverse("register"),
            {
                "email": "newuser@example.com",
                "password1": "StrongPass!2026",
                "password2": "StrongPass!2026",
                "phone": "+79990000000",
                "country": "Россия",
            },
        )

        self.assertRedirects(
            response,
            reverse("home"),
        )

        user = User.objects.get(
            email="newuser@example.com",
        )

        self.assertTrue(
            user.check_password("StrongPass!2026"),
        )

        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            user.pk,
        )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].to,
            ["newuser@example.com"],
        )

    def test_user_login(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "test@example.com",
                "password": "StrongPass!2026",
            },
        )

        self.assertRedirects(
            response,
            reverse("home"),
        )

        self.assertTrue(
            self.client.session.get("_auth_user_id"),
        )

    def test_user_login_with_wrong_password(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "test@example.com",
                "password": "WrongPassword!2026",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            self.client.session.get("_auth_user_id"),
        )

    def test_user_logout(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("logout"),
        )

        self.assertRedirects(
            response,
            reverse("home"),
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )


