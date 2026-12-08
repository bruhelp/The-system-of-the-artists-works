"""Общие примеси для классовых представлений проекта."""


class DataMixin:
    """Унифицировать заголовки, пагинацию и контекст страниц."""

    title_page = None
    paginate_by = 6
    extra_context = {}

    def __init__(self, *args, **kwargs):
        # Копируем словарь, чтобы настройки страниц не влияли друг на друга.
        self.extra_context = dict(self.extra_context)
        if self.title_page:
            self.extra_context["title"] = self.title_page
        super().__init__(*args, **kwargs)

    def get_mixin_context(self, context, **kwargs):
        """Добавить общий заголовок и дополнительные данные."""
        if self.title_page:
            context["title"] = self.title_page
        context.update(self.extra_context)
        context.update(kwargs)
        return context

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context)
