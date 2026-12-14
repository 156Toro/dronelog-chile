"""Ayuda integrada (manual de usuario dentro de la aplicación)."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.staticfiles import finders
from django.views.generic import TemplateView

from .contenido import PREGUNTAS, temas_para

VIDEO = "ayuda/recorrido.webm"


class Ayuda(LoginRequiredMixin, TemplateView):
    template_name = "ayuda/ayuda.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["temas"] = temas_para(self.request.user)
        ctx["preguntas"] = PREGUNTAS
        ctx["video"] = VIDEO if finders.find(VIDEO) else None
        return ctx
