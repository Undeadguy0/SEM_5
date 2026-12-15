"""Проверка страниц Django."""

import pytest

pytest.importorskip("django")

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from django.test import override_settings  # noqa: E402

from bookings.models import Booking  # noqa: E402
from rooms.models import Room  # noqa: E402


User = get_user_model()


def _client() -> Client:
    return Client(SERVER_NAME="localhost")


def _login(client: Client, username="ivanov", password="pass12345"):
    user, _ = User.objects.get_or_create(
        username=username,
        defaults={
            "name": "Иванов И.И.",
            "email": f"{username}@example.com",
        },
    )
    user.name = user.name or "Иванов И.И."
    user.email = user.email or f"{username}@example.com"
    user.set_password(password)
    user.save()
    client.force_login(user)
    return user


def _ensure_room():
    room, _ = Room.objects.get_or_create(
        pk=1,
        defaults={
            "name": "Переговорная «Альфа»",
            "capacity": 8,
            "equipment": "проектор, экран",
        },
    )
    Room.objects.get_or_create(
        pk=3,
        defaults={
            "name": "Переговорная «Гамма»",
            "capacity": 6,
            "equipment": "проектор, маркерная доска",
        },
    )
    return room


def _ensure_booking(user, room=None, **kwargs):
    room = room or _ensure_room()
    defaults = {
        "user": user,
        "room": room,
        "booking_date": "2026-09-29",
        "start_time": "10:00",
        "end_time": "11:30",
        "topic": "Планёрка отдела разработки",
        "status": Booking.Status.ACTIVE,
    }
    defaults.update(kwargs)
    booking, _ = Booking.objects.get_or_create(
        id=defaults.pop("id", 1),
        defaults=defaults,
    )
    # Ensure ownership for tests
    if booking.user_id != user.pk:
        booking.user = user
        booking.save(update_fields=["user"])
    return booking


def test_index_has_navigation():
    response = _client().get("/")
    text = response.content.decode()
    assert response.status_code == 200
    assert "Система бронирования переговорных" in text
    assert "Статистика" in text
    assert "Помещения (" in text
    assert "Roomly" in text
    assert 'class="nav' in text
    assert 'class="btn btn-primary' in text
    assert 'name="viewport"' in text


def test_room_list_and_detail():
    client = _client()
    _ensure_room()
    listing = client.get("/rooms/")
    listing_text = listing.content.decode()
    assert listing.status_code == 200
    assert "Переговорная «Альфа»" in listing_text
    assert "Найти свободное помещение" in listing_text
    assert "list-group" in listing_text

    room = Room.objects.get(pk=1)
    detail = client.get(room.get_absolute_url())
    detail_text = detail.content.decode()
    assert detail.status_code == 200
    assert room.slug in room.get_absolute_url()
    assert "Вместимость: 8 мест." in detail_text
    assert "Большое помещение:" in detail_text
    assert "card-body" in detail_text
    assert (
        "Переговорная свободна" in detail_text
        or "Переговорная уже занята" in detail_text
    )

    missing = client.get("/rooms/net-takogo-pomeshcheniya/")
    assert missing.status_code == 404
    assert "Помещение не найдено." in missing.content.decode()


def test_booking_list_and_detail():
    client = _client()
    user = _login(client)
    room = _ensure_room()
    _ensure_booking(user, room)

    listing = client.get("/bookings/")
    listing_text = listing.content.decode()
    assert listing.status_code == 200
    assert "Иванов И.И." in listing_text
    assert "bg-success" in listing_text

    detail = client.get("/bookings/1/")
    detail_text = detail.content.decode()
    assert detail.status_code == 200
    assert "Планёрка отдела разработки" in detail_text
    assert "ivanov@example.com" in detail_text
    assert "Активно" in detail_text

    missing = client.get("/bookings/999/")
    assert missing.status_code == 404
    assert "Бронирование не найдено." in missing.content.decode()


def test_available_rooms_by_date():
    client = _client()
    _ensure_room()
    form = client.get("/rooms/available/")
    form_text = form.content.decode()
    assert form.status_code == 200
    assert "Свободные помещения" in form_text
    assert 'name="date"' in form_text

    found = client.get("/rooms/available/?date=2026-09-29")
    found_text = found.content.decode()
    assert found.status_code == 200
    assert "Переговорная «Альфа»" not in found_text
    assert "Переговорная «Гамма»" in found_text


def test_statistics_page():
    _ensure_room()
    response = _client().get("/bookings/statistics/")
    text = response.content.decode()
    assert response.status_code == 200
    assert "Статистика бронирований" in text
    assert "Активных:" in text
    assert "Отменённых:" in text
    assert "Завершённых:" in text
    assert "Переговорная «Альфа»" in text


@override_settings(DEBUG=False)
def test_unknown_url_uses_custom_404():
    response = _client().get("/no-such-page/")
    text = response.content.decode()
    assert response.status_code == 404
    assert "Страница не найдена" in text


def test_room_search_by_name_and_equipment():
    client = _client()
    _ensure_room()
    by_name = client.get("/rooms/?q=Гамма")
    by_name_text = by_name.content.decode()
    assert by_name.status_code == 200
    assert "Переговорная «Гамма»" in by_name_text
    assert "Переговорная «Альфа»" not in by_name_text

    by_equipment = client.get("/rooms/?q=проектор")
    by_equipment_text = by_equipment.content.decode()
    assert "Переговорная «Альфа»" in by_equipment_text
    assert "Переговорная «Гамма»" in by_equipment_text
    assert "Без названия" not in by_equipment_text


def test_available_rooms_reject_bad_date():
    _ensure_room()
    response = _client().get("/rooms/available/?date=не-дата")
    text = response.content.decode()
    assert response.status_code == 200
    assert "Укажите корректную дату." in text
    assert "Переговорная «Гамма»" not in text


def test_booking_filters_sort_and_search():
    client = _client()
    user = _login(client)
    room = _ensure_room()
    _ensure_booking(user, room, id=1, topic="Планёрка отдела разработки")
    Booking.objects.update_or_create(
        id=2,
        defaults={
            "user": user,
            "room": room,
            "booking_date": "2026-09-30",
            "start_time": "12:00",
            "end_time": "13:00",
            "topic": "Другое",
            "status": Booking.Status.ACTIVE,
        },
    )

    by_room = client.get("/bookings/?room=1&sort=room")
    by_room_text = by_room.content.decode()
    assert by_room.status_code == 200
    assert "Иванов И.И." in by_room_text

    by_topic = client.get("/bookings/?q=Планёрка")
    by_topic_text = by_topic.content.decode()
    assert "Всего: 1" in by_topic_text
    assert 'href="/bookings/1/"' in by_topic_text
    assert 'href="/bookings/2/"' not in by_topic_text

    bad_date = client.get("/bookings/?date=не-дата")
    assert "Укажите корректную дату." in bad_date.content.decode()

    bad_page = client.get("/bookings/?page=abc")
    assert bad_page.status_code == 200

    bad_sort = client.get("/bookings/?sort=name;drop")
    assert bad_sort.status_code == 200
