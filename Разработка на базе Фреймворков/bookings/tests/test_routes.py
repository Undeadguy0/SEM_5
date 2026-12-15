"""Тесты маршрутов бронирований."""

from django.urls import resolve, reverse

from bookings import views


def test_booking_routes_resolve():
    """Основные маршруты бронирований разрешаются в нужные view."""
    assert resolve(reverse("bookings:bookings")).func.view_class is views.BookingListView
    assert resolve(reverse("bookings:booking_create")).func.view_class is views.BookingCreateView
    assert resolve(reverse("bookings:detail", kwargs={"booking_id": 1})).func.view_class is views.BookingDetailView
    assert resolve(reverse("bookings:booking_update", kwargs={"booking_id": 1})).func.view_class is views.BookingUpdateView
    assert resolve(reverse("bookings:booking_cancel", kwargs={"booking_id": 1})).func is views.booking_cancel
