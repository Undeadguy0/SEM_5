"""Тесты разграничения доступа."""

from django.utils import timezone

from bookings.models import Booking


def test_anonymous_cannot_create_booking(client, room):
    """Неавторизованный пользователь не может создать бронирование."""
    response = client.get("/bookings/create/")
    assert response.status_code == 302
    assert "/users/login/" in response.url


def test_user_sees_only_own_bookings(auth_client, user, another_user, room, another_room):
    """Список содержит только бронирования текущего пользователя."""
    Booking.objects.create(
        room=room, user=user,
        booking_date=timezone.localdate() + timezone.timedelta(days=1),
        start_time="10:00", end_time="11:00", topic="Моя",
    )
    Booking.objects.create(
        room=another_room, user=another_user,
        booking_date=timezone.localdate() + timezone.timedelta(days=2),
        start_time="10:00", end_time="11:00", topic="Чужая",
    )
    response = auth_client.get("/bookings/?q=Моя")
    text = response.content.decode()
    assert "Моя" in text
    assert "Чужая" not in text


def test_user_cannot_edit_foreign_booking(client, another_user, booking):
    """Редактирование чужой брони недоступно."""
    client.force_login(another_user)
    response = client.get(f"/bookings/{booking.pk}/edit/")
    assert response.status_code == 404
