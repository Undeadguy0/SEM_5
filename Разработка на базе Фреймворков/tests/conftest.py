"""Общие фикстуры для тестов Roomly."""

import importlib.util
import os

import pytest

if importlib.util.find_spec("django") is not None:
    import django

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "roomly.settings")
    django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402

from bookings.models import Booking  # noqa: E402
from rooms.models import Room  # noqa: E402

User = get_user_model()


@pytest.fixture
def client():
    """Тестовый HTTP-клиент Django."""
    return Client(SERVER_NAME="localhost")


@pytest.fixture
def user(db=None):
    """Обычный пользователь-владелец бронирований."""
    user, _ = User.objects.get_or_create(
        username="owner",
        defaults={"name": "Иванов И.И.", "email": "owner@example.com"},
    )
    user.name = "Иванов И.И."
    user.email = "owner@example.com"
    user.set_password("Pass12345!")
    user.save()
    return user


@pytest.fixture
def another_user(db=None):
    """Второй пользователь для проверки разграничения доступа."""
    user, _ = User.objects.get_or_create(
        username="other",
        defaults={"name": "Петров П.П.", "email": "other@example.com"},
    )
    user.name = "Петров П.П."
    user.email = "other@example.com"
    user.set_password("Pass12345!")
    user.save()
    return user


@pytest.fixture
def room(db=None):
    """Тестовое помещение."""
    return Room.objects.create(
        name="Переговорная «Альфа»",
        capacity=8,
        equipment="проектор, экран",
    )


@pytest.fixture
def another_room(db=None):
    """Второе помещение."""
    return Room.objects.create(
        name="Переговорная «Гамма»",
        capacity=6,
        equipment="маркерная доска",
    )


@pytest.fixture
def booking(user, room):
    """Активное бронирование владельца."""
    return Booking.objects.create(
        room=room,
        user=user,
        booking_date=timezone.localdate() + timezone.timedelta(days=1),
        start_time="10:00",
        end_time="11:00",
        topic="Планёрка",
        status=Booking.Status.ACTIVE,
    )


@pytest.fixture
def auth_client(client, user):
    """Клиент, авторизованный владельцем."""
    client.force_login(user)
    return client
