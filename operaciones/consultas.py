"""Consultas de resumen. En PostgreSQL se delegan a la función `fn_resumen_empresa`."""
from datetime import date
from decimal import Decimal

from django.db import connection
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate

from .models import Operacion


def resumen_empresa(empresa, desde=date(2000, 1, 1), hasta=date(2100, 1, 1)):
    """Vuelos, horas, km, aeronaves y pilotos distintos de una empresa en un rango de fechas."""
    if connection.vendor == "postgresql":
        with connection.cursor() as c:
            c.execute("SELECT * FROM fn_resumen_empresa(%s, %s, %s)", [empresa.pk, desde, hasta])
            vuelos, horas, km, aeronaves, pilotos = c.fetchone()
    else:
        qs = (Operacion.objects.filter(empresa=empresa)
              .annotate(dia=TruncDate("inicio")).filter(dia__range=(desde, hasta)))
        t = qs.aggregate(vuelos=Count("id"), s=Sum("duracion_s"), d=Sum("distancia_m"),
                         aeronaves=Count("aeronave", distinct=True), pilotos=Count("piloto", distinct=True))
        vuelos, aeronaves, pilotos = t["vuelos"], t["aeronaves"], t["pilotos"]
        horas = round(Decimal((t["s"] or 0) / 3600), 2)
        km = round(Decimal((t["d"] or 0) / 1000), 2)
    return {"vuelos": vuelos, "horas": horas, "km": km, "aeronaves": aeronaves, "pilotos": pilotos,
            "tiempo_texto": tiempo_texto(horas), "distancia_texto": distancia_texto(km)}


def tiempo_texto(horas):
    """Tiempo volado legible: «3 h 12 min» o «4 min» (los vuelos de prueba duran segundos)."""
    minutos = round(float(horas) * 60)
    return f"{minutos // 60} h {minutos % 60:02d} min" if minutos >= 60 else f"{minutos} min"


def distancia_texto(km):
    km = float(km)
    return f"{km:.1f} km".replace(".", ",") if km >= 1 else f"{round(km * 1000)} m"
