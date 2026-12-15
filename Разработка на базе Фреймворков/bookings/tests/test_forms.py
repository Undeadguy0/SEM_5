"""Тесты формы бронирования."""

from django.utils import timezone

from bookings.forms import BookingForm
from bookings.models import Booking


def test_booking_form_rejects_past_date(room):
    """Прошедшая дата отклоняется."""
    form = BookingForm(data={
        "room": room.pk,
        "booking_date": (timezone.localdate() - timezone.timedelta(days=1)).isoformat(),
        "start_time": "10:00",
        "end_time": "11:00",
        "topic": "Прошлое",
    })
    assert not form.is_valid()
    assert "booking_date" in form.errors


def test_booking_form_rejects_bad_time_interval(room):
    """Время окончания должно быть позже начала."""
    form = BookingForm(data={
        "room": room.pk,
        "booking_date": (timezone.localdate() + timezone.timedelta(days=1)).isoformat(),
        "start_time": "11:00",
        "end_time": "10:00",
        "topic": "Интервал",
    })
    assert not form.is_valid()
    assert "end_time" in form.errors


def test_booking_form_accepts_valid_data(room):
    """Корректные данные проходят валидацию."""
    form = BookingForm(data={
        "room": room.pk,
        "booking_date": (timezone.localdate() + timezone.timedelta(days=1)).isoformat(),
        "start_time": "10:00",
        "end_time": "11:00",
        "topic": "Встреча",
    })
    assert form.is_valid(), form.errors
