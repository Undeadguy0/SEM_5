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
  number: 14,
  teacher: "Ящун Т.В.",
  teacher-position: "доц.",
  student: "Бунто М. В.",
  topic: "РАБОТА С ПОЛЬЗОВАТЕЛЯМИ В DJANGO",
  year: 2026,
)

*Тема проекта:* система бронирования переговорных комнат (Roomly)

= Цель работы

Изучить встроенные механизмы управления пользователями Django: пользовательскую модель на основе `AbstractUser`, аутентификацию и авторизацию, регистрацию, смену и восстановление пароля, отправку электронной почты, разграничение доступа к представлениям и объектам. Применить эти механизмы в проекте Roomly, сохранив существующую архитектуру и правила предметной области.

= Выполненные задания Яндекс Практикума

#table(
  columns: (auto, 1fr),
  [*Раздел*], [*Выполненные темы*],
  [Пользователи в Django], [Работа с пользователями; отправка писем и файловый почтовый бэкенд; страницы входа/выхода; смена и восстановление пароля; регистрация; разграничение доступа.],
  [Доработка проекта], [Настройка страниц ошибок; комментарии/связанные модели и оптимизация запросов (изучение тем раздела); использование Debug Toolbar.],
  [Финальный проект спринта], [Регистрация и профиль; пагинация; изображения; создание/редактирование/удаление публикаций; отложенная публикация; комментарии; статические страницы и почта.],
)

= Пользовательская модель

Модель `users.User` переведена на `AbstractUser`, добавлено поле `name`. В настройках подключена пользовательская модель, связь бронирования использует `settings.AUTH_USER_MODEL`.

```python
class User(AbstractUser):
    """Учётная запись пользователя системы бронирования."""

    name = models.CharField(max_length=150, verbose_name="Имя")
    REQUIRED_FIELDS = ["email", "name"]

    def __str__(self) -> str:
        return self.name or self.username
```

```python
# roomly/settings.py
AUTH_USER_MODEL = "users.User"
LOGIN_URL = "users:login"
LOGIN_REDIRECT_URL = "homepage:index"
LOGOUT_REDIRECT_URL = "homepage:index"
```

В админке модель зарегистрирована через `CustomUserAdmin(UserAdmin)` с отображением `username`, `name`, `email`, `is_staff`, `is_active` и дополнительным полем `name` в fieldsets.

После смены модели старые миграции приложений `users/rooms/bookings/homepage` были пересозданы, база создана заново командами `makemigrations` и `migrate` (по инструкции ПР14).

= Регистрация, вход и выход

Для входа и выхода используются встроенные `LoginView` и `LogoutView`. Регистрация реализована через `CreateView` и форму `RegistrationForm(UserCreationForm)` с собственной проверкой email.

```python
class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Электронная почта")
    name = forms.CharField(required=True, max_length=150, label="Имя")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "Пользователь с таким email уже зарегистрирован.",
            )
        return email
```

Маршруты пользователей подключены в `users/urls.py` (`app_name = "users"`) и включены в проект по префиксу `/users/`. После регистрации пользователь попадает на страницу успешной регистрации (`users:registration_done`).

В навигации отображается состояние авторизации: для гостя — ссылки «Войти» и «Регистрация», для авторизованного пользователя — имя/ссылка на профиль и кнопка выхода (POST + CSRF).

= Профиль пользователя

Профиль доступен по адресу `/users/profile/<username>/` (`ProfileView`), редактирование — `/users/profile/edit/` (`ProfileUpdateView`, `LoginRequiredMixin`). Редактируются поля `name` и `email`, логин отображается только для чтения. В профиле выводятся бронирования пользователя.

```python
class ProfileUpdateView(DataMixin, LoginRequiredMixin, UpdateView):
    model = User
    form_class = ProfileForm
    template_name = "users/profile_edit.html"
    title_page = "Редактирование профиля"

    def get_object(self, queryset=None):
        return self.request.user
```

= Смена и восстановление пароля

Использованы встроенные представления Django: `PasswordChangeView`, `PasswordChangeDoneView`, `PasswordResetView`, `PasswordResetDoneView`, `PasswordResetConfirmView`, `PasswordResetCompleteView`. Для них настроены шаблоны в `templates/registration/`.

Почтовый бэкенд — файловый:

```python
EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = BASE_DIR / "sent_emails"
```

Письмо восстановления формируется шаблоном `registration/password_reset_email.html`, ссылка ведёт на `users:password_reset_confirm` с `uidb64` и `token`.

= Разграничение доступа к бронированиям

Доступ к бронированиям ограничен владельцем:

- создание доступно только авторизованным (`LoginRequiredMixin`);
- владелец нового бронирования назначается на сервере: `form.instance.user = self.request.user`;
- список бронирований показывает только записи текущего пользователя;
- просмотр, редактирование и отмена доступны только владельцу (чужие/отсутствующие записи дают 404);
- отмена выполняется POST-обработчиком с `@login_required`.

```python
class BookingCreateView(DataMixin, LoginRequiredMixin, CreateView):
    # ...
    def form_valid(self, form):
        # ... проверка занятости ...
        form.instance.user = self.request.user
        return super().form_valid(form)

class BookingDetailView(DataMixin, LoginRequiredMixin, DetailView):
    def get_queryset(self):
        return Booking.objects.select_related("room", "user").filter(
            user=self.request.user,
        )
```

Фильтр бронирований скорректирован после введения разграничения: удалены фильтр и сортировка по пользователю, остальные параметры (дата, помещение, статус, сортировка, тема) работают.

Помещения и статистика остаются доступными без авторизации.

= Проверка сценариев

Проверены сценарии:

- регистрация нового пользователя и страница успешной регистрации;
- вход/выход, отображение навигации для гостя и авторизованного пользователя;
- редактирование профиля (name/email) и смена пароля;
- восстановление пароля через файловый почтовый бэкенд (`sent_emails/`);
- создание бронирования: владелец назначается автоматически;
- список/деталь/редактирование/отмена доступны только владельцу;
- обращение к чужому/несуществующему бронированию возвращает 404;
- помещения и статистика доступны неавторизованному пользователю.

#[
  ```bash
  $ python manage.py check
  System check identified no issues (0 silenced).
  ```

  ```bash
  $ pytest -q
  ..............................................                           [100%]
  46 passed in 1.12s
  ```
]

= Контрольная точка Git

Изменения ПР14 зафиксированы отдельным коммитом в репозитории (код + отчёт).

= Вывод

В Roomly настроена пользовательская модель на основе `AbstractUser`, подключены встроенные механизмы Django для входа/выхода, регистрации, смены и восстановления пароля, отправки писем через файловый бэкенд. Реализованы профиль пользователя и разграничение доступа к бронированиям: пользователь работает только со своими записями, владелец назначается на сервере. Существующая функциональность помещений, фильтрации и статистики сохранена.
