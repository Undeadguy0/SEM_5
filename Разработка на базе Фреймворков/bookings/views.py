"""Страницы бронирований."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.db.models import Count
from django.db.models import F
from django.db.models import Max
from django.db.models import Q
from django.http import Http404
from django.http import HttpRequest
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView
from django.views.generic import DetailView
from django.views.generic import ListView
from django.views.generic import UpdateView

from bookings.forms import BookingFilterForm
from bookings.forms import BookingForm
from bookings.models import Booking
from homepage.views import http_not_found
from roomly.utils import DataMixin
from rooms.models import Room
from users.models import User


SORT_FIELDS = {
    "date": "booking_date",
    "room": "room__name",
}
OCCUPIED_MESSAGE = (
    "Выбранное помещение уже забронировано на эту дату."
)


class BookingListView(DataMixin, LoginRequiredMixin, ListView):
    """Показать бронирования текущего пользователя."""

    model = Booking
    template_name = "bookings/booking_list.html"
    context_object_name = "bookings"
    allow_empty = True
    title_page = "Список бронирований"
    extra_context = {
        "page_description": "Просмотр и фильтрация активных бронирований",
    }

    def get_queryset(self):
        """Вернуть бронирования пользователя с учётом фильтров."""
        request = self.request
        if request.GET:
            submitted = request.GET.copy()
            if not submitted.get("status"):
                submitted["status"] = "active"
            if not submitted.get("sort"):
                submitted["sort"] = "date"
            form = BookingFilterForm(submitted)
        else:
            form = BookingFilterForm()

        error = ""
        booking_date = None
        room_id = None
        query = ""
        sort = "date"
        status = "active"
        form_valid = form.is_bound and form.is_valid()
        if form_valid:
            booking_date = form.cleaned_data.get("date")
            room = form.cleaned_data.get("room")
            room_id = room.pk if room else None
            query = (form.cleaned_data.get("q") or "").strip()
            sort = form.cleaned_data.get("sort") or "date"
            status = form.cleaned_data.get("status") or "active"
        elif form.is_bound:
            error = "Проверьте корректность параметров фильтрации."

        if status == "cancelled":
            bookings_data = Booking.objects.cancelled()
        elif status == "completed":
            bookings_data = Booking.objects.completed()
        else:
            bookings_data = Booking.objects.active()
            status = "active"

        # Показываем только бронирования текущего пользователя.
        bookings_data = bookings_data.filter(user=request.user)

        if sort not in SORT_FIELDS:
            sort = "date"
        if form_valid:
            if booking_date:
                bookings_data = bookings_data.for_date(booking_date)
            if room_id:
                bookings_data = bookings_data.filter(room_id=room_id)
            if query:
                bookings_data = bookings_data.filter(
                    topic__icontains=query,
                )

        bookings_data = bookings_data.annotate(
            room_name=F("room__name"),
            capacity=F("room__capacity"),
            user_name=F("user__name"),
        ).order_by(SORT_FIELDS[sort], "id")
        bookings_data = bookings_data.values(
            "id",
            "booking_date",
            "start_time",
            "end_time",
            "topic",
            "status",
            "room_name",
            "capacity",
            "user_name",
        )

        self.filter_form = form
        self.filter_error = error
        self.filter_query = query
        self.filter_sort = sort
        self.filter_status = status
        return bookings_data

    def get_context_data(self, **kwargs):
        """Добавить в шаблон фильтры и параметры списка."""
        context = super().get_context_data(**kwargs)
        context["form"] = getattr(self, "filter_form", BookingFilterForm())
        context["query"] = getattr(self, "filter_query", "")
        context["sort"] = getattr(self, "filter_sort", "date")
        context["status"] = getattr(self, "filter_status", "active")
        context["error"] = getattr(self, "filter_error", "")
        return self.get_mixin_context(context)


class BookingDetailView(DataMixin, LoginRequiredMixin, DetailView):
    """Показать карточку бронирования владельца."""

    model = Booking
    template_name = "bookings/booking_detail.html"
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        """Ограничить доступ бронированиями текущего пользователя."""
        return Booking.objects.select_related("room", "user").filter(
            user=self.request.user,
        )

    def get(self, request, *args, **kwargs):
        """Вернуть карточку или понятную страницу 404."""
        try:
            self.object = self.get_object()
        except Http404:
            return _missing_booking(request)
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        """Добавить динамический заголовок страницы."""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Бронирование № {self.object.pk}",
        )


class BookingCreateView(DataMixin, LoginRequiredMixin, CreateView):
    """Создать бронирование для текущего пользователя."""

    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"
    context_object_name = "booking"
    success_url = reverse_lazy("bookings:bookings")
    title_page = "Создание бронирования"

    def get_initial(self):
        """Подставить сегодняшнюю дату по умолчанию."""
        initial = super().get_initial()
        initial.setdefault("booking_date", timezone.localdate())
        return initial

    def form_valid(self, form):
        """Проверить доступность помещения и сохранить бронь."""
        room = form.cleaned_data["room"]
        booking_date = form.cleaned_data["booking_date"]
        is_booked = (
            Booking.objects.active()
            .filter(room=room, booking_date=booking_date)
            .exists()
        )
        if is_booked:
            form.add_error(None, OCCUPIED_MESSAGE)
            return self.form_invalid(form)
        # Владелец бронирования назначается на стороне сервера.
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        """Добавить заголовок в контекст формы."""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context)


class BookingUpdateView(DataMixin, LoginRequiredMixin, UpdateView):
    """Изменить активное бронирование владельца."""

    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"
    success_url = reverse_lazy("bookings:bookings")
    title_page = "Редактирование бронирования"

    def get_queryset(self):
        """Разрешить редактирование только своих активных бронирований."""
        return Booking.objects.active().filter(user=self.request.user)

    def get_object(self, queryset=None):
        """Вернуть активное бронирование или закэшированный объект."""
        if hasattr(self, "object") and self.object is not None:
            return self.object
        return super().get_object(queryset)

    def dispatch(self, request, *args, **kwargs):
        """Вернуть понятную 404 для чужой или отсутствующей брони."""
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        try:
            self.object = self.get_object()
        except Http404:
            return _missing_booking(request)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        """Проверить доступность помещения с учётом текущей записи."""
        room = form.cleaned_data["room"]
        booking_date = form.cleaned_data["booking_date"]
        is_booked = (
            Booking.objects.active()
            .filter(room=room, booking_date=booking_date)
            .exclude(pk=self.object.pk)
            .exists()
        )
        if is_booked:
            form.add_error(None, OCCUPIED_MESSAGE)
            return self.form_invalid(form)
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        """Добавить заголовок в контекст формы."""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context)


def _missing_booking(request: HttpRequest) -> HttpResponse:
    """Вернуть страницу 404 для отсутствующей или чужой брони."""
    return http_not_found(
        request,
        "Бронирование не найдено.",
        "bookings:bookings",
        "К списку бронирований",
    )


@login_required
@require_POST
def booking_cancel(
    request: HttpRequest,
    booking_id: int,
) -> HttpResponse:
    """Отменить активное бронирование владельца."""
    try:
        booking = get_object_or_404(
            Booking.objects.active().filter(user=request.user),
            pk=booking_id,
        )
    except Http404:
        return _missing_booking(request)
    booking.cancel()
    return redirect("bookings:bookings")


def statistics(request: HttpRequest) -> HttpResponse:
    """Показать сводку по статусам, помещениям и организаторам."""
    status_stats = Booking.objects.aggregate(
        total_bookings=Count("id"),
        active_bookings=Count(
            "id",
            filter=Q(status=Booking.Status.ACTIVE),
        ),
        cancelled_bookings=Count(
            "id",
            filter=Q(status=Booking.Status.CANCELLED),
        ),
        completed_bookings=Count(
            "id",
            filter=Q(status=Booking.Status.COMPLETED),
        ),
    )
    summary = Room.objects.aggregate(
        rooms_count=Count("id"),
        average_capacity=Avg("capacity"),
        max_capacity=Max("capacity"),
    )
    by_room = Room.objects.annotate(
        bookings_count=Count(
            "bookings",
            filter=Q(bookings__status=Booking.Status.ACTIVE),
        ),
        room_name=F("name"),
    ).values(
        "room_name",
        "bookings_count",
    ).order_by("-bookings_count", "room_name")
    popular = by_room.filter(bookings_count__gt=1)
    by_user = User.objects.annotate(
        bookings_count=Count(
            "bookings",
            filter=Q(bookings__status=Booking.Status.ACTIVE),
        ),
        user_name=F("name"),
    ).values(
        "user_name",
        "bookings_count",
    ).order_by("-bookings_count", "user_name")
    context = {
        "status_stats": status_stats,
        "summary": summary,
        "statistics": by_room,
        "by_user": by_user,
        "popular": popular,
        "users": User.objects.order_by("name"),
    }
    return render(request, "bookings/statistics.html", context)
