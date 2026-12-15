"""Регистрация пользователей в админке."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from bookings.models import Booking
from users.models import User


class BookingInline(admin.TabularInline):
    """Связанные бронирования на карточке пользователя."""

    model = Booking
    fields = ("room", "booking_date", "status")
    extra = 0
    can_delete = False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Администрирование пользовательской модели."""

    list_display = (
        "id",
        "username",
        "name",
        "email",
        "is_staff",
        "is_active",
    )
    list_display_links = ("id", "name")
    search_fields = ("username", "name", "email")
    ordering = ("name",)
    list_per_page = 20
    inlines = (BookingInline,)

    fieldsets = UserAdmin.fieldsets + (
        (
            "Дополнительная информация",
            {"fields": ("name",)},
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Дополнительная информация",
            {"fields": ("name", "email")},
        ),
    )
