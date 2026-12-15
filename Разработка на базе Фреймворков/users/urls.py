"""Маршруты пользователей и аутентификации."""

from django.contrib.auth import views as auth_views
from django.urls import path
from django.urls import reverse_lazy

from users import views

app_name = "users"

urlpatterns = [
    # Страница входа пользователя.
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
        ),
        name="login",
    ),
    # Выход пользователя из системы.
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
    # Регистрация нового пользователя.
    path(
        "registration/",
        views.RegisterView.as_view(),
        name="registration",
    ),
    # Страница успешной регистрации.
    path(
        "registration/done/",
        views.RegistrationDoneView.as_view(),
        name="registration_done",
    ),
    # Редактирование собственного профиля.
    path(
        "profile/edit/",
        views.ProfileUpdateView.as_view(),
        name="profile_edit",
    ),
    # Профиль пользователя.
    path(
        "profile/<str:username>/",
        views.ProfileView.as_view(),
        name="profile",
    ),
    # Смена пароля.
    path(
        "password_change/",
        auth_views.PasswordChangeView.as_view(
            template_name="registration/password_change_form.html",
            success_url=reverse_lazy("users:password_change_done"),
        ),
        name="password_change",
    ),
    path(
        "password_change/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="registration/password_change_done.html",
        ),
        name="password_change_done",
    ),
    # Восстановление пароля.
    path(
        "password_reset/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/password_reset_form.html",
            email_template_name="registration/password_reset_email.html",
            subject_template_name="registration/password_reset_subject.txt",
            success_url=reverse_lazy("users:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password_reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="registration/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/password_reset_confirm.html",
            success_url=reverse_lazy("users:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="registration/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),
]
