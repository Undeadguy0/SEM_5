"""Общие примеси для классовых представлений."""


class DataMixin:
    """Добавляет общие настройки контекста и пагинации."""

    # Заголовок страницы по умолчанию.
    title_page = None
    # Количество записей на странице для классов-списков.
    paginate_by = 5
    # Дополнительные статические данные для шаблона.
    extra_context = {}

    def __init__(self, *args, **kwargs):
        """Подготовить статический контекст представления."""
        # Копируем словарь, чтобы не менять атрибут класса.
        base_extra = dict(getattr(self, "extra_context", {}) or {})
        self.extra_context = base_extra
        super().__init__(*args, **kwargs)
        # Если заголовок задан, включаем его в контекст
        # через словарь extra_context.
        if self.title_page:
            self.extra_context.setdefault("title", self.title_page)

    def get_mixin_context(self, context, **kwargs):
        """Дополнить контекст заголовком и переданными данными."""
        # Добавляем заголовок, если он задан в классе представления.
        if self.title_page:
            context.setdefault("title", self.title_page)
        # Дополняем контекст переданными значениями.
        context.update(kwargs)
        return context

    def paginate_queryset(self, queryset, page_size):
        """Вернуть страницу, мягко обрабатывая неверный номер."""
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page_kwarg = self.page_kwarg
        page_number = (
            self.kwargs.get(page_kwarg)
            or self.request.GET.get(page_kwarg)
            or 1
        )
        page = paginator.get_page(page_number)
        return (paginator, page, page.object_list, page.has_other_pages())
