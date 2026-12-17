"""Общие фикстуры для тестов Roomly."""

import os

import pytest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "roomly.settings")

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402

from bookings.models import Booking  # noqa: E402
from rooms.models import Room  # noqa: E402

User = get_user_model()


@pytest.fixture(autouse=True)
def enable_db_access_for_all_tests(db):
    """Дать всем тестам доступ к изолированной тестовой БД."""


@pytest.fixture
def client():
    """Тестовый HTTP-клиент Django."""
    return Client(SERVER_NAME="localhost")


@pytest.fixture
def user(db):
    """Обычный пользователь-владелец бронирований."""
    account, _ = User.objects.get_or_create(
        username="owner",
        defaults={"name": "Иванов И.И.", "email": "owner@example.com"},
    )
    account.name = "Иванов И.И."
    account.email = "owner@example.com"
    account.set_password("Pass12345!")
    account.save()
    return account


@pytest.fixture
def another_user(db):
    """Второй пользователь для проверки разграничения доступа."""
    account, _ = User.objects.get_or_create(
        username="other",
        defaults={"name": "Петров П.П.", "email": "other@example.com"},
    )
    account.name = "Петров П.П."
    account.email = "other@example.com"
    account.set_password("Pass12345!")
    account.save()
    return account


@pytest.fixture
def room(db):
    """Тестовое помещение."""
    return Room.objects.create(
        name="Переговорная «Альфа»",
        capacity=8,
        equipment="проектор, экран",
    )


@pytest.fixture
def another_room(db):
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
