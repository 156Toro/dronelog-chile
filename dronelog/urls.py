from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from ayuda.views import Ayuda
from cuentas import views as c
from flota import views as f
from operaciones import api, reportes, views as o


def salud(request):
    """Monitorización: responde 200 si la aplicación y la base de datos están operativas, 503 si no."""
    try:
        connection.ensure_connection()
        base_datos = "ok"
    except DatabaseError:
        base_datos = "sin conexión"
    estado = "ok" if base_datos == "ok" else "degradado"
    return JsonResponse({"estado": estado, "version": settings.VERSION, "base_datos": base_datos},
                        status=200 if estado == "ok" else 503)


urlpatterns = [
    path("", c.Inicio.as_view(), name="inicio"),
    path("ingresar/", c.Ingreso.as_view(), name="login"),
    path("salir/", LogoutView.as_view(), name="logout"),
    path("empresas/", c.EmpresaLista.as_view(), name="empresas"),
    path("empresas/nueva/", c.EmpresaCrear.as_view(), name="empresa_crear"),
    path("usuarios/", c.UsuarioLista.as_view(), name="usuarios"),
    path("usuarios/nuevo/", c.UsuarioCrear.as_view(), name="usuario_crear"),
    path("usuarios/<int:pk>/", c.UsuarioEditar.as_view(), name="usuario_editar"),
    path("sincronizacion/", c.TokenSincronizacion.as_view(), name="token"),
    path("pilotos/", f.PilotoLista.as_view(), name="pilotos"),
    path("pilotos/nuevo/", f.PilotoCrear.as_view(), name="pilotos_crear"),
    path("pilotos/<int:pk>/", f.PilotoEditar.as_view(), name="pilotos_editar"),
    path("aeronaves/", f.AeronaveLista.as_view(), name="aeronaves"),
    path("aeronaves/nueva/", f.AeronaveCrear.as_view(), name="aeronaves_crear"),
    path("aeronaves/<int:pk>/", f.AeronaveEditar.as_view(), name="aeronaves_editar"),
    path("baterias/", f.BateriaLista.as_view(), name="baterias"),
    path("baterias/nueva/", f.BateriaCrear.as_view(), name="baterias_crear"),
    path("baterias/<int:pk>/", f.BateriaEditar.as_view(), name="baterias_editar"),
    path("registros/", o.RegistroLista.as_view(), name="registros"),
    path("registros/<int:pk>/", o.RegistroDetalle.as_view(), name="registro_detalle"),
    path("operaciones/", o.OperacionLista.as_view(), name="operaciones"),
    path("operaciones/<int:pk>/", o.OperacionDetalle.as_view(), name="operacion_detalle"),
    path("operaciones/excel/", reportes.ExportarExcel.as_view(), name="operaciones_excel"),
    path("operaciones/bitacora.pdf", reportes.BitacoraPDF.as_view(), name="bitacora_pdf"),
    path("panel/", reportes.Panel.as_view(), name="panel"),
    path("operaciones/<int:pk>/datos/", o.OperacionDatos.as_view(), name="operacion_datos"),
    path("api/v1/token/", obtain_auth_token, name="api_token"),
    path("api/v1/registros/", api.RegistroListaCrear.as_view(), name="api_registros"),
    path("api/v1/registros/<int:pk>/", api.RegistroDetalle.as_view(), name="api_registro_detalle"),
    path("ayuda/", Ayuda.as_view(), name="ayuda"),
    path("salud/", salud, name="salud"),
    path("admin/", admin.site.urls),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
