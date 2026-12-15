#import "@local/mirea_title_list:1.0.0": *
#import "@local/gost:1.0.0": *
#import "@preview/codly:2.0.0" as codly

#show: make-gost
#show: codly.theme("dark")
#show raw.where(block: true): codly.new

#let shot(what) = block(
  width: 100%,
  inset: 8pt,
  stroke: (paint: red, dash: "dashed"),
  text(fill: red)[*СКРИНШОТ:* #what],
)

#titlepage(
  discipline: "Разработка приложений на базе фреймворков",
  group: "ЭФБО-16-24",
  number: 15,
  teacher: "Ящун Т.В.",
  teacher-position: "доц.",
  student: "Бунто М. В.",
  topic: "АВТОМАТИЗИРОВАННОЕ ТЕСТИРОВАНИЕ ПРИЛОЖЕНИЯ",
  year: 2026,
)

*Тема проекта:* система бронирования переговорных комнат (Roomly)

= Цель работы

Изучить подходы и инструменты автоматизированного тестирования Python/Django-приложений, освоить `pytest` и `pytest-django`, сформировать набор автоматизированных тестов для проверки функциональности проекта Roomly.

= Выполненные задания Яндекс Практикума

#table(
  columns: (auto, 1fr),
  [*Раздел*], [*Выполненные темы*],
  [Тестирование], [Основы тестирования, виды тестов, тестирование на Python.],
  [Библиотеки для тестирования], [Установка и использование `pytest`, написание тестов, фикстуры и параметризация.],
  [Pytest для Django], [Настройка окружения, тестирование маршрутов/представлений, моделей/форм, пользователей и разграничения доступа.],
)

= Настройка окружения тестирования

В корне проекта добавлен `pytest.ini` с настройками Django и путями поиска тестов.

```ini
[pytest]
DJANGO_SETTINGS_MODULE = roomly.settings
python_files = tests.py test_*.py *_tests.py
testpaths = tests bookings/tests users/tests rooms/tests
addopts = -ra
```

Общие фикстуры вынесены в `conftest.py`: `client`, `user`, `another_user`, `room`, `another_room`, `booking`, `auth_client`. Фикстуры подготавливают тестовые данные и позволяют переиспользовать пользователей/помещения/бронирования в разных тестах.

```python
@pytest.fixture
def user(db=None):
    """Обычный пользователь-владелец бронирований."""
    user, _ = User.objects.get_or_create(
        username="owner",
        defaults={"name": "Иванов И.И.", "email": "owner@example.com"},
    )
    user.set_password("Pass12345!")
    user.save()
    return user
```

= Структура тестов

Тесты организованы по приложениям проекта:

```text
conftest.py
pytest.ini
tests/                 # существующие тесты проекта
bookings/tests/
  test_models.py
  test_forms.py
  test_routes.py
  test_views.py
users/tests/
  test_auth.py
  test_access.py
rooms/tests/
  test_views.py
```

= Тестирование моделей и бизнес-логики

В `bookings/tests/test_models.py` проверяются создание объекта бронирования, связи `Booking -> Room/User`, строковое представление, отмена (`cancel()` сохраняет запись и меняет статус), а также методы менеджера/QuerySet: `active()`, `cancelled()`, `completed()`, `for_date()`.

```python
def test_booking_queryset_methods(user, room, another_room):
    today = timezone.localdate()
    active = Booking.objects.create(room=room, user=user, booking_date=today,
        start_time="10:00", end_time="11:00", topic="A")
    cancelled = Booking.objects.create(room=another_room, user=user, booking_date=today,
        start_time="12:00", end_time="13:00", topic="B",
        status=Booking.Status.CANCELLED)
    assert active in Booking.objects.active()
    assert cancelled in Booking.objects.cancelled()
```

= Тестирование маршрутов и представлений

В `bookings/tests/test_routes.py` проверяется разрешение URL-имён в классы/функции представлений (`reverse` + `resolve`).

В `bookings/tests/test_views.py` проверяются HTTP-статусы, редирект анонимного пользователя на логин, отображение списка и деталей, создание/редактирование/отмена бронирования, 404 для чужих объектов.

```python
def test_booking_list_requires_login(client):
    response = client.get("/bookings/")
    assert response.status_code == 302
    assert "/users/login/" in response.url
```

= Тестирование форм

В `bookings/tests/test_forms.py` проверяются корректные данные, отклонение прошедшей даты и некорректного интервала времени. В представлениях дополнительно проверяется бизнес-правило занятости помещения и исключение текущей записи при редактировании.

```python
def test_booking_form_rejects_past_date(room):
    form = BookingForm(data={
        "room": room.pk,
        "booking_date": (timezone.localdate() - timezone.timedelta(days=1)).isoformat(),
        "start_time": "10:00", "end_time": "11:00", "topic": "Прошлое",
    })
    assert not form.is_valid()
    assert "booking_date" in form.errors
```

= Тестирование пользователей и разграничения доступа

В `users/tests/test_auth.py` проверяются хеширование пароля, регистрация, вход/выход и редактирование профиля. В `users/tests/test_access.py` проверяется, что анонимный пользователь не может создавать бронирование, пользователь видит только свои бронирования, а чужие бронирования недоступны для просмотра/редактирования/отмены.

```python
def test_user_cannot_edit_foreign_booking(client, another_user, booking):
    client.force_login(another_user)
    response = client.get(f"/bookings/{booking.pk}/edit/")
    assert response.status_code == 404
```

= Запуск и результаты

#[
  ```bash
  $ python manage.py check
  System check identified no issues (0 silenced).
  ```

  ```bash
  $ pytest -q
  .....................................................................    [100%]
  69 passed, 1 warning in 5.60s
  ```
]

Предупреждение о `DJANGO_SETTINGS_MODULE` в этом запуске связано с отсутствием `pytest-django` в текущем окружении; сама настройка в `pytest.ini` присутствует.

= Контрольная точка Git

Изменения ПР15 зафиксированы отдельным коммитом в репозитории.

= Вывод

Для Roomly настроено автоматизированное тестирование на базе `pytest`/`pytest-django`: добавлен `pytest.ini`, общие фикстуры и тесты по приложениям. Набор проверяет модели и бизнес-логику бронирований, маршруты и представления, формы, регистрацию/аутентификацию/профиль и разграничение доступа. Полный запуск тестов после исправления найденных несоответствий прошёл успешно.
