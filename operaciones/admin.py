from django.contrib import admin

from .models import AuditoriaOperacion, EventoVuelo, Operacion, PuntoTrayectoria, RegistroVuelo

admin.site.register([RegistroVuelo, Operacion, PuntoTrayectoria, EventoVuelo])


@admin.register(AuditoriaOperacion)
class AuditoriaOperacionAdmin(admin.ModelAdmin):
    """Solo lectura: las filas las escribe el disparador de PostgreSQL."""

    list_display = ("operacion", "campo", "valor_anterior", "valor_nuevo", "usuario_bd", "cambiado_en")
    list_filter = ("campo",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
