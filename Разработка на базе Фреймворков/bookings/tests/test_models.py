"""Тесты моделей и менеджера бронирований."""

from django.utils import timezone

from bookings.models import Booking


def test_booking_create_and_relations(user, room):
    """Бронирование создаётся и связано с пользователем и помещением."""
    booking = Booking.objects.create(
        room=room,
        user=user,
        booking_date=timezone.localdate() + timezone.timedelta(days=2),
        start_time="09:00",
        end_time="10:00",
        topic="Совещание",
    )
    assert booking.pk is not None
    assert booking.room == room
    assert booking.user == user
    assert booking.status == Booking.Status.ACTIVE
    assert "Совещание" not in str(booking)  # __str__ returns room/date/user
    assert str(room) in str(booking)


def test_booking_cancel_sets_status(booking):
    """Отмена меняет статус, но не удаляет запись."""
    booking.cancel()
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED
    assert Booking.objects.filter(pk=booking.pk).exists()


def test_booking_queryset_methods(user, room, another_room):
    """Менеджер фильтрует активные/отменённые/завершённые брони."""
    today = timezone.localdate()
    active = Booking.objects.create(
        room=room, user=user, booking_date=today,
        start_time="10:00", end_time="11:00", topic="A",
    )
    cancelled = Booking.objects.create(
        room=another_room, user=user, booking_date=today,
        start_time="12:00", end_time="13:00", topic="B",
        status=Booking.Status.CANCELLED,
    )
    completed = Booking.objects.create(
        room=room, user=user, booking_date=today + timezone.timedelta(days=1),
        start_time="14:00", end_time="15:00", topic="C",
        status=Booking.Status.COMPLETED,
    )

    assert active in Booking.objects.active()
    assert cancelled not in Booking.objects.active()
    assert cancelled in Booking.objects.cancelled()
    assert completed in Booking.objects.completed()
    assert active in Booking.objects.for_date(today)
    assert completed not in Booking.objects.for_date(today)
