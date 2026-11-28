from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.core.mail import send_mail
from django.urls import reverse_lazy
from django.views.generic import CreateView

from config.settings import DEFAULT_FROM_EMAIL
from users.forms import UserRegistrationForm, UserLoginForm
from users.models import User


class UserRegistrationView(CreateView):
    model = User
    form_class = UserRegistrationForm
    template_name = "users/registration.html"
    success_url = reverse_lazy("home")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["files"] = self.request.FILES
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)

        login(self.request, self.object)

        send_mail(
            subject="Добро пожаловать в интернет-магазин",
            message=(
                f"Здравствуйте, {self.object.email}!\n\n"
                "Спасибо за регистрацию в нашем интернет-магазине.\n"
                "Теперь вы можете просматривать, создавать, редактировать "
                "и удалять продукты."
            ),
            from_email=DEFAULT_FROM_EMAIL,
            recipient_list=[self.object.email],
            fail_silently=False,
        )

        return response


class UserLoginView(LoginView):
    form_class = UserLoginForm
    template_name = "users/login.html"


class UserLogoutView(LogoutView):
    next_page = reverse_lazy("home")
