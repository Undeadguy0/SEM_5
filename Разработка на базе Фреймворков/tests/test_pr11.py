"""Формы бронирования и загрузка изображения помещения."""

from datetime import timedelta
from io import BytesIO
from pathlib import Path

import pytest

pytest.importorskip("django")
pytest.importorskip("PIL")

from django.contrib.auth import get_user_model  # noqa: E402
from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402
from PIL import Image  # noqa: E402

from bookings.models import Booking  # noqa: E402
from django.conf import settings  # noqa: E402
from rooms.models import Room  # noqa: E402


User = get_user_model()


def _client(**kwargs) -> Client:
    return Client(SERVER_NAME="localhost", **kwargs)


def _login(client: Client, username="owner"):
    user, _ = User.objects.get_or_create(
        username=username,
        defaults={"name": "Иванов И.И.", "email": f"{username}@example.com"},
    )
    user.name = user.name or "Иванов И.И."
    user.email = user.email or f"{username}@example.com"
    user.set_password("pass12345")
    user.save()
    client.force_login(user)
    return user


def _png(name: str = "room.png") -> SimpleUploadedFile:
    buffer = BytesIO()
    Image.new("RGB", (8, 8), "red").save(buffer, format="PNG")
    return SimpleUploadedFile(
        name,
        buffer.getvalue(),
        content_type="image/png",
    )


def _booking_data(room_id, selected, topic):
    return {
        "room": room_id,
        "booking_date": selected.isoformat(),
        "start_time": "10:00",
        "end_time": "11:00",
        "topic": topic,
    }


def _ensure_room(pk=3, name="Переговорная «Гамма»", capacity=6):
    room, _ = Room.objects.get_or_create(
        pk=pk,
        defaults={"name": name, "capacity": capacity, "equipment": "проектор"},
    )
    return room


def test_filter_form_keeps_values_and_rejects_bad_date():
    """Форма фильтрации проверяет GET и не падает на мусоре."""
    client = _client()
    user = _login(client)
    room = _ensure_room(pk=1, name="Переговорная «Альфа»", capacity=8)
    Booking.objects.create(
        room=room, user=user, booking_date=timezone.localdate() + timedelta(days=10),
        start_time="09:00", end_time="10:00", topic="Планёрка", status=Booking.Status.ACTIVE,
    )
    page = client.get("/bookings/?date=2026-09-29&room=1&sort=room")
    text = page.content.decode()
    assert page.status_code == 200
    assert 'value="2026-09-29"' in text
    assert "Применить фильтры" in text
    assert "csrfmiddlewaretoken" in text

    bad_room = client.get("/bookings/?room=99999")
    assert bad_room.status_code == 200
    assert "Проверьте корректность параметров фильтрации." in (
        bad_room.content.decode()
    )


def test_create_edit_and_cancel_booking():
    """Создание, конфликт, правка и отмена работают для владельца."""
    client = _client()
    user = _login(client)
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)
    later = today + timedelta(days=2)
    room = _ensure_room(pk=3)
    other = _ensure_room(pk=1, name="Переговорная «Альфа»", capacity=8)
    before = Booking.objects.count()

    past = client.post(
        "/bookings/create/",
        _booking_data(room.pk, today - timedelta(days=1), "Прошлое"),
    )
    assert past.status_code == 200
    assert "Нельзя создать бронирование на прошедшую дату." in past.content.decode()
    assert Booking.objects.filter(topic="Прошлое").count() == 0

    turned = client.post(
        "/bookings/create/",
        {**_booking_data(room.pk, tomorrow, "Интервал"), "end_time": "09:00"},
    )
    assert turned.status_code == 200
    assert "позже времени начала" in turned.content.decode()

    created = client.post(
        "/bookings/create/",
        _booking_data(room.pk, tomorrow, "Новая планёрка"),
    )
    assert created.status_code == 302
    booking = Booking.objects.get(topic="Новая планёрка")
    assert booking.status == Booking.Status.ACTIVE
    assert booking.user_id == user.pk
    assert Booking.objects.count() == before + 1

    conflict = client.post(
        "/bookings/create/",
        _booking_data(room.pk, tomorrow, "Повтор"),
    )
    assert conflict.status_code == 200
    assert "уже забронировано" in conflict.content.decode()

    same = client.post(
        f"/bookings/{booking.pk}/edit/",
        _booking_data(room.pk, tomorrow, "Новая планёрка"),
    )
    assert same.status_code == 302

    other_booking = Booking.objects.create(
        room=other,
        user=user,
        booking_date=later,
        start_time="12:00",
        end_time="13:00",
        topic="Вторая",
    )
    clash = client.post(
        f"/bookings/{other_booking.pk}/edit/",
        _booking_data(room.pk, tomorrow, "Вторая"),
    )
    assert clash.status_code == 200
    assert "уже забронировано" in clash.content.decode()

    missing = client.get("/bookings/999/edit/")
    assert missing.status_code == 404

    opened = client.get(f"/bookings/{booking.pk}/cancel/")
    assert opened.status_code == 405
    cancelled = client.post(f"/bookings/{booking.pk}/cancel/")
    assert cancelled.status_code == 302
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED
    again = client.post(f"/bookings/{booking.pk}/cancel/")
    assert again.status_code == 404


def test_room_image_upload():
    """Картинка сохраняется в media и видна на карточке."""
    client = _client()
    created = client.post(
        "/rooms/create/",
        {"name": "Кабинет с фото", "capacity": 6, "equipment": "доска", "image": _png()},
    )
    assert created.status_code == 302
    room = Room.objects.get(name="Кабинет с фото")
    assert room.image.name.startswith("rooms/")
    assert Path(room.image.path).is_file()
    detail = client.get(room.get_absolute_url())
    assert detail.status_code == 200
    assert room.image.url in detail.content.decode()

    empty = Room.objects.get_or_create(pk=2, defaults={"name": "Пустая", "capacity": 2, "equipment": ""})[0]
    page = client.get(empty.get_absolute_url())
    assert "Изображение не загружено." in page.content.decode()


def test_create_form_requires_csrf_token():
    """POST без токена не создаёт бронь."""
    client = _client(enforce_csrf_checks=True)
    user = _login(client)
    room = _ensure_room(pk=1, name="Переговорная «Альфа»", capacity=8)
    page = client.get("/bookings/create/")
    assert page.status_code == 200
    assert "csrfmiddlewaretoken" in page.content.decode()
    today = timezone.localdate()
    blocked = client.post("/bookings/create/", _booking_data(room.pk, today, "Без токена"))
    assert blocked.status_code == 403
    assert Booking.objects.filter(topic="Без токена").count() == 0
