"""Тесты страницы статистики бронирований."""

from django.utils import timezone

from bookings.models import Booking


def test_statistics_page_available_for_auth_user(
    auth_client,
    user,
    room,
    another_room,
):
    """Страница статистики доступна авторизованному пользователю."""
    today = timezone.localdate()
    Booking.objects.create(
        room=room,
        user=user,
        booking_date=today + timezone.timedelta(days=4),
        start_time="10:00",
        end_time="11:00",
        topic="Активная для статистики",
        status=Booking.Status.ACTIVE,
    )
    Booking.objects.create(
        room=another_room,
        user=user,
        booking_date=today + timezone.timedelta(days=5),
        start_time="12:00",
        end_time="13:00",
        topic="Отменённая для статистики",
        status=Booking.Status.CANCELLED,
    )
    Booking.objects.create(
        room=room,
        user=user,
        booking_date=today - timezone.timedelta(days=1),
        start_time="09:00",
        end_time="10:00",
        topic="Завершённая для статистики",
        status=Booking.Status.COMPLETED,
    )

    response = auth_client.get("/bookings/statistics/")
    assert response.status_code == 200
    assert "status_stats" in response.context
    assert response.context["status_stats"]["active_bookings"] >= 1
    assert response.context["status_stats"]["cancelled_bookings"] >= 1
    assert response.context["status_stats"]["completed_bookings"] >= 1
