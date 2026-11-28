from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import get_user_model


User = get_user_model()


class UserRegistrationForm(UserCreationForm):

    class Meta:
        model = User
        fields = (
            "email",
            "password1",
            "password2",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Настройка внешнего вида полей
        for field_name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"

        # Электронная почта
        self.fields["email"].label = "Электронная почта"
        self.fields["email"].widget.attrs["placeholder"] = (
            "Введите электронную почту"
        )

        # Пароль
        self.fields["password1"].label = "Пароль"
        self.fields["password1"].widget.attrs["placeholder"] = "Пароль"

        # Подтверждение пароля
        self.fields["password2"].label = "Подтверждение пароля"
        self.fields["password2"].widget.attrs["placeholder"] = (
            "Повторите пароль"
        )
        self.fields["password2"].help_text = (
            "Введите тот же пароль ещё раз для подтверждения."
        )

    def clean_email(self):
        email = self.cleaned_data.get("email", "").lower()

        if User.objects.filter(email=email).exists():
            raise forms.ValidationError(
                "Пользователь с такой электронной почтой уже зарегистрирован."
            )

        return email


class UserLoginForm(AuthenticationForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"

        if "username" in self.fields:
            self.fields["username"].label = "Электронная почта"
            self.fields["username"].widget.attrs["placeholder"] = (
                "Введите электронную почту"
            )

        if "password" in self.fields:
            self.fields["password"].label = "Пароль"
            self.fields["password"].widget.attrs["placeholder"] = "Пароль"
