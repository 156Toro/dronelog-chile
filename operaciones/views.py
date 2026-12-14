from django.contrib import messages
from django.urls import reverse
from django.views.generic import DetailView, ListView, UpdateView

from cuentas.models import Rol
from cuentas.permisos import EmpresaMixin, RolRequeridoMixin

from .filtros import filtrar, operaciones_visibles
from .forms import DatosOperacionForm
from .models import Operacion, RegistroVuelo


class RegistroLista(EmpresaMixin, ListView):
    """Pantalla M2: registros DJI recibidos y su estado (HU-11)."""

    roles = (Rol.ADMIN_EMPRESA, Rol.PILOTO)
    model = RegistroVuelo
    template_name = "operaciones/registros.html"
    paginate_by = 25

    def get_queryset(self):
        qs = super().get_queryset().select_related("enviado_por", "operacion__aeronave")
        if self.request.user.tiene_rol(Rol.PILOTO):
            qs = qs.filter(enviado_por=self.request.user)
        estado = self.request.GET.get("estado")
        return qs.filter(estado=estado) if estado else qs


class RegistroDetalle(EmpresaMixin, DetailView):
    roles = (Rol.ADMIN_EMPRESA, Rol.PILOTO)
    model = RegistroVuelo
    template_name = "operaciones/registro_detalle.html"

    def get_queryset(self):
        qs = super().get_queryset().select_related("operacion__aeronave", "operacion__bateria", "operacion__piloto")
        if self.request.user.tiene_rol(Rol.PILOTO):
            qs = qs.filter(enviado_por=self.request.user)
        return qs


# ---------------------------------------------------------------- Sprint 2: operaciones (HU-12 a HU-15)
CONSULTAN = (Rol.ADMIN_EMPRESA, Rol.PILOTO, Rol.VISUALIZADOR)


class OperacionLista(RolRequeridoMixin, ListView):
    """Pantalla M3: operaciones de la empresa, con filtros por fecha, piloto y aeronave (HU-12, HU-17, HU-18)."""

    roles = CONSULTAN
    template_name = "operaciones/operaciones.html"
    paginate_by = 25

    def get_queryset(self):
        self.filtro, qs = filtrar(self.request.user, self.request.GET)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["filtro"] = self.filtro
        consulta = self.request.GET.copy()
        consulta.pop("page", None)
        ctx["consulta"] = consulta.urlencode()
        ctx["puede_exportar"] = self.request.user.tiene_rol(Rol.ADMIN_EMPRESA, Rol.VISUALIZADOR)
        return ctx


class OperacionDetalle(RolRequeridoMixin, DetailView):
    """Pantalla M4: detalle del vuelo y su recorrido en el mapa (HU-13, HU-14)."""

    roles = CONSULTAN
    template_name = "operaciones/operacion_detalle.html"
    context_object_name = "op"

    def get_queryset(self):
        return operaciones_visibles(self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        op = self.object
        puntos = list(op.puntos.values_list("latitud", "longitud", "altura_m", "bateria_pct", "segundo"))
        # Se muestran hasta 1.500 puntos: suficiente para el trazo y liviano para el navegador.
        paso = max(1, len(puntos) // 1500)
        muestra = puntos[::paso]
        ctx["trayectoria"] = [[p[0], p[1]] for p in muestra if p[0] or p[1]]
        ctx["perfil"] = [[round(p[4], 1), round(p[2], 1), p[3]] for p in muestra]
        ctx["n_puntos"] = len(puntos)
        ctx["eventos"] = op.eventos.all()
        ctx["puede_editar"] = self.request.user.tiene_rol(Rol.ADMIN_EMPRESA)
        ctx["cambios"] = op.auditoria.all()[:10]
        return ctx


class OperacionDatos(RolRequeridoMixin, UpdateView):
    """HU-15: el administrador completa misión, lugar y observaciones. Cada cambio queda auditado."""

    roles = (Rol.ADMIN_EMPRESA,)
    form_class = DatosOperacionForm
    template_name = "formulario.html"
    extra_context = {"titulo": "Datos de la operación"}

    def get_queryset(self):
        return Operacion.objects.filter(empresa=self.request.user.empresa)

    def form_valid(self, form):
        messages.success(self.request, "Datos de la operación guardados.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("operacion_detalle", args=[self.object.pk])
