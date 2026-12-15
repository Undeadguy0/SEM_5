#import "@local/mirea_title_list:1.0.0": *
#import "@local/gost:1.0.0": *
#import "@preview/codly:2.0.0" as codly

#show: make-gost
#show: codly.theme("dark")
#show raw.where(block: true): codly.new

// Заглушка под скриншот: заменить на #figure(image("..."), caption: [...])
#let shot(what) = block(
  width: 100%,
  inset: 8pt,
  stroke: (paint: red, dash: "dashed"),
  text(fill: red)[*СКРИНШОТ:* #what],
)
#let todo(what) = text(fill: red)[*TODO:* #what]

#titlepage(
  discipline: "Разработка приложений на базе фреймворков",
  group: "ЭФБО-16-24",
  number: 13,
  teacher: "Ящун Т.В.",
  teacher-position: "доц.",
  student: "Бунто М. В.",
  topic: "РАБОТА С КЛАССАМИ ПРЕДСТАВЛЕНИЙ CBV",
  year: 2026,
)

*Тема проекта:* система бронирования переговорных комнат (Roomly)

*Коммит гит:* 73f8f81

= Цель работы

Изучить представления Django на основе классов (Class-Based Views, CBV), освоить использование встроенных классов `TemplateView`, `ListView`, `DetailView`, `CreateView` и `UpdateView`, настройку постраничного вывода, формирование дополнительного контекста, переопределение методов классовых представлений и применение классов-примесей (mixins) для унификации рутинных операций при сохранении ранее реализованной функциональности проекта Roomly.

= Выполненные задания Яндекс Практикума

Раздел «Представления: расширенные возможности»:

#table(
  columns: (auto, 1fr),
  [*Урок*], [*Изученный материал*],
  [Постраничный вывод информации], [Пагинация и постраничный вывод данных с использованием `Paginator`/`page_obj`.],
  [CBV: view-классы вместо view-функций], [Принципы работы CBV, использование встроенных классов представлений и `as_view()`.],
  [Представление отдельного объекта: класс DetailView], [Отображение подробной информации об объекте по первичному ключу.],
  [Статичные страницы и класс TemplateView], [Отображение страниц на основе шаблонов через `TemplateView`.],
)

= Реализация классовых представлений

Функциональные представления бронирований и главной страницы переведены на CBV. Маршруты подключены через `as_view()`, имена URL сохранены.

#table(
  columns: (auto, auto, 1fr),
  [*Страница*], [*Класс*], [*Назначение*],
  [`/`], [`HomePageView(TemplateView)`], [Главная страница со сводкой по помещениям и активным бронированиям.],
  [`/bookings/`], [`BookingListView(DataMixin, ListView)`], [Список бронирований с фильтрацией, сортировкой и пагинацией.],
  [`/bookings/<id>/`], [`BookingDetailView(DataMixin, DetailView)`], [Карточка бронирования.],
  [`/bookings/create/`], [`BookingCreateView(DataMixin, CreateView)`], [Создание бронирования через `BookingForm`.],
  [`/bookings/<id>/edit/`], [`BookingUpdateView(DataMixin, UpdateView)`], [Редактирование активного бронирования.],
)

```python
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
```

```python
urlpatterns = [
    path("", views.BookingListView.as_view(), name="bookings"),
    path("create/", views.BookingCreateView.as_view(), name="booking_create"),
    path("<int:booking_id>/edit/", views.BookingUpdateView.as_view(), name="booking_update"),
    path("<int:booking_id>/cancel/", views.booking_cancel, name="booking_cancel"),
    path("<int:booking_id>/", views.BookingDetailView.as_view(), name="detail"),
]
```

= Постраничный вывод и сохранение параметров фильтрации

`BookingListView` наследуется от `ListView`. Значение `paginate_by` задаёт примесь `DataMixin` (5 записей на страницу). Выборка, фильтрация и сортировка выполняются в `get_queryset()`: учитываются статус, дата, помещение, пользователь, тема и белый список полей сортировки `SORT_FIELDS`. Параметры фильтра и сообщение об ошибке сохраняются в атрибутах представления и передаются в шаблон через `get_context_data()`.

В шаблоне пагинация использует `page_obj` и тег `{% querystring page=... %}`, поэтому GET-параметры фильтрации сохраняются при переходе между страницами.

```python
class BookingListView(DataMixin, ListView):
    """Показать бронирования с фильтрами и страницами."""

    model = Booking
    template_name = "bookings/booking_list.html"
    context_object_name = "bookings"
    allow_empty = True
    title_page = "Список бронирований"
    extra_context = {
        "page_description": "Просмотр и фильтрация активных бронирований",
    }

    def get_queryset(self):
        """Вернуть бронирования с учётом фильтров и сортировки."""
        # ... проверка BookingFilterForm, выбор статуса/сортировки ...
        bookings_data = bookings_data.annotate(
            room_name=F("room__name"),
            capacity=F("room__capacity"),
            user_name=F("user__name"),
        ).order_by(SORT_FIELDS[sort], "id")
        return bookings_data.values(
            "id", "booking_date", "start_time", "end_time", "topic",
            "status", "room_name", "capacity", "user_name",
        )

    def get_context_data(self, **kwargs):
        """Добавить в шаблон фильтры и параметры списка."""
        context = super().get_context_data(**kwargs)
        context["form"] = getattr(self, "filter_form", BookingFilterForm())
        context["query"] = getattr(self, "filter_query", "")
        context["sort"] = getattr(self, "filter_sort", "date")
        context["status"] = getattr(self, "filter_status", "active")
        context["error"] = getattr(self, "filter_error", "")
        return self.get_mixin_context(context)
```

```html
{% if page_obj.paginator.num_pages > 1 %}
<nav class="mt-4" aria-label="Навигация по страницам">
  <ul class="pagination justify-content-center">
    {% if page_obj.has_previous %}
      <li class="page-item">
        <a class="page-link" href="{% querystring page=page_obj.previous_page_number %}">Назад</a>
      </li>
    {% endif %}
    {% for page_number in page_obj.paginator.page_range %}
      {% if page_number == page_obj.number %}
        <li class="page-item active"><span class="page-link">{{ page_number }}</span></li>
      {% else %}
        <li class="page-item"><a class="page-link" href="{% querystring page=page_number %}">{{ page_number }}</a></li>
      {% endif %}
    {% endfor %}
  </ul>
</nav>
{% endif %}
```

= Детальный просмотр бронирования

`BookingDetailView` использует `DetailView`, получает объект по `pk_url_kwarg = "booking_id"` и загружает связанные данные через `select_related("room", "user")`. Заголовок страницы формируется динамически в `get_context_data()` через `get_mixin_context()`. При обращении к несуществующему бронированию возвращается страница 404 с переходом к списку.

```python
class BookingDetailView(DataMixin, DetailView):
    """Показать карточку одного бронирования."""

    model = Booking
    template_name = "bookings/booking_detail.html"
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        """Загрузить бронирование вместе со связанными объектами."""
        return Booking.objects.select_related("room", "user")

    def get_context_data(self, **kwargs):
        """Добавить динамический заголовок страницы."""
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Бронирование № {self.object.pk}",
        )
```

= Создание и редактирование бронирований через CBV

`CreateView` и `UpdateView` используют существующую `BookingForm` (совместимость с ПР11 сохранена), общий шаблон `booking_form.html` и `success_url` на список бронирований. Бизнес-проверки вынесены в `form_valid()`: перед сохранением проверяется, что на выбранную дату нет другого активного бронирования помещения. При редактировании текущая запись исключается через `exclude(pk=self.object.pk)`. Если помещение занято, форма получает общую ошибку и повторно отображается.

```python
class BookingCreateView(DataMixin, CreateView):
    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"
    success_url = reverse_lazy("bookings:bookings")
    title_page = "Создание бронирования"

    def form_valid(self, form):
        room = form.cleaned_data["room"]
        booking_date = form.cleaned_data["booking_date"]
        is_booked = Booking.objects.active().filter(
            room=room, booking_date=booking_date,
        ).exists()
        if is_booked:
            form.add_error(None, OCCUPIED_MESSAGE)
            return self.form_invalid(form)
        form.instance.user = form.cleaned_data["user"]
        return super().form_valid(form)
```

```python
class BookingUpdateView(DataMixin, UpdateView):
    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"
    pk_url_kwarg = "booking_id"
    success_url = reverse_lazy("bookings:bookings")
    title_page = "Редактирование бронирования"

    def get_queryset(self):
        return Booking.objects.active()

    def form_valid(self, form):
        room = form.cleaned_data["room"]
        booking_date = form.cleaned_data["booking_date"]
        is_booked = Booking.objects.active().filter(
            room=room, booking_date=booking_date,
        ).exclude(pk=self.object.pk).exists()
        if is_booked:
            form.add_error(None, OCCUPIED_MESSAGE)
            return self.form_invalid(form)
        form.instance.user = form.cleaned_data["user"]
        return super().form_valid(form)
```

Отмена бронирования оставлена POST-обработчиком: запись не удаляется, а переводится в статус `cancelled` методом `Booking.cancel()`.

= Примесь DataMixin

Повторяющиеся настройки вынесены в `roomly/utils.py`. Примесь задаёт заголовок страницы, размер страницы и дополнительный контекст; динамический заголовок добавляется методом `get_mixin_context()`. В наследовании `DataMixin` указана первой.

```python
class DataMixin:
    """Добавляет общие настройки контекста и пагинации."""

    title_page = None
    paginate_by = 5
    extra_context = {}

    def __init__(self, *args, **kwargs):
        base_extra = dict(getattr(self, "extra_context", {}) or {})
        self.extra_context = base_extra
        super().__init__(*args, **kwargs)
        if self.title_page:
            self.extra_context.setdefault("title", self.title_page)

    def get_mixin_context(self, context, **kwargs):
        if self.title_page:
            context.setdefault("title", self.title_page)
        context.update(kwargs)
        return context
```

Базовый шаблон выводит заголовок вкладки из контекста:

```html
<title>{% block title %}{% if title %}{{ title }} – Roomly{% else %}Roomly{% endif %}{% endblock %}</title>
```

= Проверка пользовательских сценариев

Проверены основные сценарии ПР13:

- главная страница открывается через `TemplateView`;
- список бронирований отображается через `ListView`, работает пагинация;
- фильтры и сортировка сохраняются при переходе по страницам (`querystring`);
- карточка бронирования открывается через `DetailView`;
- создание и редактирование работают через CBV, ошибки формы отображаются;
- повторная бронь занятого помещения отклоняется; при редактировании текущая запись не конфликтует сама с собой;
- отмена выполняется POST-запросом и меняет статус на `cancelled`.

#[
  ```bash
  $ python manage.py check
  System check identified no issues (0 silenced).
  ```

  ```bash
  $ pytest -q
  ..............................................                           [100%]
  46 passed in 0.32s
  ```
]

= Контрольная точка Git

Изменения ПР13 зафиксированы отдельным коммитом в репозитории:

#[
  ```bash
  $ git log --oneline -1
  73f8f81 feat(frameworks): реализовать CBV и пагинацию для ПР13
  ```
]

= Вывод

В ходе практической работы представления Roomly переведены на CBV: главная страница — на `TemplateView`, список бронирований — на `ListView`, карточка — на `DetailView`, создание и редактирование — на `CreateView`/`UpdateView`. Постраничный вывод и передача контекста реализованы средствами классовых представлений, а повторяющиеся настройки вынесены в `DataMixin`. Ранее реализованные формы, проверки занятости, фильтрация, CSRF-защита и отмена бронирования через смену статуса сохранены.
