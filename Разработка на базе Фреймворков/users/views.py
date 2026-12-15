"""Представления регистрации и профиля."""

from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView
from django.views.generic import DetailView
from django.views.generic import TemplateView
from django.views.generic import UpdateView

from bookings.models import Booking
from roomly.utils import DataMixin
from users.forms import ProfileForm
from users.forms import RegistrationForm

User = get_user_model()


class RegisterView(DataMixin, CreateView):
    """Регистрация нового пользователя."""

    model = User
    form_class = RegistrationForm
    template_name = "users/registration.html"
    success_url = reverse_lazy("users:registration_done")
    title_page = "Регистрация"


class RegistrationDoneView(DataMixin, TemplateView):
    """Страница успешной регистрации."""

    template_name = "users/registration_done.html"
    title_page = "Регистрация завершена"


class ProfileView(DataMixin, DetailView):
    """Профиль пользователя с его бронированиями."""

    model = User
    template_name = "users/profile.html"
    context_object_name = "profile_user"
    slug_field = "username"
    slug_url_kwarg = "username"

    def get_context_data(self, **kwargs):
        """Добавить бронирования пользователя в контекст."""
        context = super().get_context_data(**kwargs)
        bookings = (
            Booking.objects.filter(user=self.object)
            .select_related("room")
            .order_by("-booking_date", "-id")
        )
        context["bookings"] = bookings
        return self.get_mixin_context(
            context,
            title=f"Профиль: {self.object.name or self.object.username}",
        )


class ProfileUpdateView(DataMixin, LoginRequiredMixin, UpdateView):
    """Редактирование собственного профиля."""

    model = User
    form_class = ProfileForm
    template_name = "users/profile_edit.html"
    title_page = "Редактирование профиля"

    def get_object(self, queryset=None):
        """Вернуть текущего авторизованного пользователя."""
        return self.request.user

    def get_success_url(self):
        """После сохранения открыть профиль пользователя."""
        return reverse_lazy(
            "users:profile",
            kwargs={"username": self.request.user.username},
        )

    def get_context_data(self, **kwargs):
        """Добавить заголовок в контекст формы."""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context)
