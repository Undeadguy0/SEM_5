"""Пользователь проекта Roomly."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Учётная запись пользователя системы бронирования."""

    # Дополнительное отображаемое имя пользователя.
    name = models.CharField(
        max_length=150,
        verbose_name="Имя",
    )

    # Поля username, email, password и служебные поля
    # наследуются от AbstractUser.
    REQUIRED_FIELDS = ["email", "name"]

    class Meta:
        """Названия модели в интерфейсе."""

        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self) -> str:
        """Вернуть имя для отображения."""
        return self.name or self.username
