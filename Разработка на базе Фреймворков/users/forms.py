"""Формы регистрации и профиля пользователя."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


class RegistrationForm(UserCreationForm):
    """Регистрация нового пользователя Roomly."""

    email = forms.EmailField(
        required=True,
        label="Электронная почта",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    name = forms.CharField(
        required=True,
        max_length=150,
        label="Имя",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    class Meta(UserCreationForm.Meta):
        """Поля формы регистрации."""

        model = User
        fields = ("username", "name", "email")
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
        }

    def clean_email(self):
        """Проверить, что email не используется другим аккаунтом."""
        email = self.cleaned_data["email"].strip().lower()
        exists = User.objects.filter(email__iexact=email).exists()
        if exists:
            raise forms.ValidationError(
                "Пользователь с таким email уже зарегистрирован.",
            )
        return email


class ProfileForm(forms.ModelForm):
    """Редактирование данных профиля пользователя."""

    class Meta:
        """Поля, доступные для изменения в профиле."""

        model = User
        fields = ("name", "email")
        labels = {
            "name": "Имя для отображения",
            "email": "Электронная почта",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
        }

    def clean_email(self):
        """Не допустить дублирование email другого пользователя."""
        email = self.cleaned_data["email"].strip().lower()
        exists = (
            User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        )
        if exists:
            raise forms.ValidationError(
                "Этот email уже используется другим пользователем.",
            )
        return email
