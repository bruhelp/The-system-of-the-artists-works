"""Представления главной страницы."""
from django.shortcuts import render
from django.views.generic import TemplateView


class HomePageView(TemplateView):
    """Показать главную страницу проекта."""

    template_name = "homepage/index.html"


def page_not_found(request, exception):
    """Вернуть пользовательскую страницу с HTTP-статусом 404."""
    return render(request, "404.html", status=404)
