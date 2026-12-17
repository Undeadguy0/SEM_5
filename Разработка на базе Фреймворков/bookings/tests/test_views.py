"""Тесты представлений бронирований."""

from django.utils import timezone

from bookings.models import Booking


def test_booking_list_requires_login(client):
    """Анонимного пользователя перенаправляет на вход."""
    response = client.get("/bookings/")
    assert response.status_code == 302
    assert "/users/login/" in response.url


def test_booking_list_context_for_auth_client(auth_client, user, room):
    """Авторизованный клиент получает 200 и список броней в контексте."""
    topic = "Список броней для контекста"
    booking = Booking.objects.create(
        room=room,
        user=user,
        booking_date=timezone.localdate() + timezone.timedelta(days=10),
        start_time="10:00",
        end_time="11:00",
        topic=topic,
        status=Booking.Status.ACTIVE,
    )
    response = auth_client.get("/bookings/", {"q": topic})
    assert response.status_code == 200
    assert "bookings" in response.context
    bookings = list(response.context["bookings"])
    assert len(bookings) >= 1
    assert any(item["id"] == booking.pk for item in bookings)


def test_booking_list_shows_only_owner_bookings(auth_client, booking, another_user, another_room):
    """В списке видны только бронирования текущего пользователя."""
    Booking.objects.create(
        room=another_room,
        user=another_user,
        booking_date=timezone.localdate() + timezone.timedelta(days=2),
        start_time="12:00",
        end_time="13:00",
        topic="Чужая бронь",
        status=Booking.Status.ACTIVE,
    )
    response = auth_client.get("/bookings/?q=Планёрка")
    text = response.content.decode()
    assert response.status_code == 200
    assert "Планёрка" in text
    assert "Чужая бронь" not in text


def test_booking_detail_owner_and_foreign(auth_client, client, booking, another_user):
    """Владелец видит бронь, другой пользователь получает 404."""
    response = auth_client.get(f"/bookings/{booking.pk}/")
    assert response.status_code == 200
    assert "Планёрка" in response.content.decode()

    client.force_login(another_user)
    foreign = client.get(f"/bookings/{booking.pk}/")
    assert foreign.status_code == 404


def test_create_booking_assigns_owner(auth_client, room, user):
    """Владелец назначается на сервере."""
    date = (timezone.localdate() + timezone.timedelta(days=3)).isoformat()
    response = auth_client.post("/bookings/create/", {
        "room": room.pk,
        "booking_date": date,
        "start_time": "10:00",
        "end_time": "11:00",
        "topic": "Новая",
    })
    assert response.status_code == 302
    booking = Booking.objects.get(topic="Новая")
    assert booking.user_id == user.pk


def test_create_booking_rejects_double_booking(auth_client, booking, room):
    """Нельзя забронировать занятое помещение на ту же дату."""
    response = auth_client.post("/bookings/create/", {
        "room": room.pk,
        "booking_date": booking.booking_date.isoformat(),
        "start_time": "12:00",
        "end_time": "13:00",
        "topic": "Конфликт",
    })
    assert response.status_code == 200
    assert "уже забронировано" in response.content.decode()
    assert not Booking.objects.filter(topic="Конфликт").exists()


def test_update_booking_allows_same_booking(auth_client, booking, room):
    """Редактирование своей брони не конфликтует с самой собой."""
    response = auth_client.post(f"/bookings/{booking.pk}/edit/", {
        "room": room.pk,
        "booking_date": booking.booking_date.isoformat(),
        "start_time": "10:00",
        "end_time": "11:00",
        "topic": "Обновлено",
    })
    assert response.status_code == 302
    booking.refresh_from_db()
    assert booking.topic == "Обновлено"


def test_cancel_booking_owner_only(client, user, another_user, booking):
    """Чужой пользователь не может отменить бронь."""
    client.force_login(another_user)
    response = client.post(f"/bookings/{booking.pk}/cancel/")
    assert response.status_code == 404
    booking.refresh_from_db()
    assert booking.status == Booking.Status.ACTIVE

    client.force_login(user)
    ok = client.post(f"/bookings/{booking.pk}/cancel/")
    assert ok.status_code == 302
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED
