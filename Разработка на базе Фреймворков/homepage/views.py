"""Главная страница и ответы 404."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from bookings.models import Booking
from rooms.models import Room


class HomePageView(TemplateView):
    """Показать описание проекта и сводку из ORM."""

    # Шаблон главной страницы.
    template_name = "homepage/index.html"

    def get_context_data(self, **kwargs):
        """Добавить в шаблон сводку из базы."""
        context = super().get_context_data(**kwargs)
        context["rooms_count"] = Room.objects.count()
        context["bookings_count"] = Booking.objects.active().count()
        return context


def page_not_found(
    request: HttpRequest,
    exception: Exception,
) -> HttpResponse:
    """Показать страницу 404 в общем каркасе сайта."""
    return render(
        request,
        "homepage/page_not_found.html",
        status=404,
    )


def http_not_found(
    request: HttpRequest,
    message: str,
    back_url_name: str,
    back_label: str,
) -> HttpResponse:
    """Вернуть каркас сайта со статусом 404.

    Args:
        request: HTTP-запрос.
        message: Пояснение, какой объект не найден.
        back_url_name: Имя маршрута для ссылки возврата.
        back_label: Текст ссылки возврата.

    Returns:
        HTTP-ответ со статусом 404.
    """
    context = {
        "message": message,
        "back_url_name": back_url_name,
        "back_label": back_label,
    }
    return render(
        request,
        "homepage/object_not_found.html",
        context,
        status=404,
    )
