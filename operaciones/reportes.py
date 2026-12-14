"""Sprint 3: panel consolidado y exportaciones (HU-16 a HU-20).

El panel y las descargas usan el mismo filtro que el listado (HU-17), de modo que lo que el
usuario ve en pantalla es lo que entrega a sus clientes o a la autoridad.
"""
from io import BytesIO

from django.db.models import Count, Max, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from cuentas.models import Rol
from cuentas.permisos import RolRequeridoMixin

from .consultas import distancia_texto, tiempo_texto
from .filtros import filtrar

CONSULTAN = (Rol.ADMIN_EMPRESA, Rol.PILOTO, Rol.VISUALIZADOR)
EXPORTAN = (Rol.ADMIN_EMPRESA, Rol.VISUALIZADOR)
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def totales(qs):
    t = qs.aggregate(vuelos=Count("id"), s=Sum("duracion_s"), m=Sum("distancia_m"), alt=Max("altura_max_m"))
    horas = (t["s"] or 0) / 3600
    km = (t["m"] or 0) / 1000
    return {"vuelos": t["vuelos"], "horas": horas, "km": km, "altura_max": t["alt"] or 0,
            "tiempo_texto": tiempo_texto(horas), "distancia_texto": distancia_texto(km)}


def agrupar(qs, campo, etiqueta):
    """Vuelos y horas por piloto, aeronave o mes, ordenados de mayor a menor actividad."""
    filas = (qs.values(campo).annotate(vuelos=Count("id"), s=Sum("duracion_s"), m=Sum("distancia_m"))
             .order_by("-s"))
    maximo = max((f["s"] or 0 for f in filas), default=0) or 1
    return [{"nombre": etiqueta(f[campo]), "vuelos": f["vuelos"], "tiempo": tiempo_texto((f["s"] or 0) / 3600),
             "distancia": distancia_texto((f["m"] or 0) / 1000), "pct": round(100 * (f["s"] or 0) / maximo)}
            for f in filas]


class Panel(RolRequeridoMixin, TemplateView):
    """Pantalla M5: vuelos y horas por período, piloto y aeronave (HU-16, HU-17, HU-18)."""

    roles = CONSULTAN
    template_name = "operaciones/panel.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        filtro, qs = filtrar(self.request.user, self.request.GET)
        qs = qs.order_by()
        empresa = self.request.user.empresa
        pilotos = dict(empresa.pilotos.values_list("pk", "nombre"))
        naves = dict(empresa.aeronaves.values_list("pk", "nombre"))
        por_mes = (qs.annotate(mes=TruncMonth("inicio")).values("mes")
                   .annotate(vuelos=Count("id"), s=Sum("duracion_s")).order_by("mes"))
        maximo = max((m["s"] or 0 for m in por_mes), default=0) or 1
        ctx.update(
            filtro=filtro, consulta=self.request.GET.urlencode(), total=totales(qs),
            por_piloto=agrupar(qs, "piloto", lambda pk: pilotos.get(pk, "Sin piloto asociado")),
            por_aeronave=agrupar(qs, "aeronave", lambda pk: naves.get(pk, "Sin aeronave")),
            por_mes=[{"nombre": f"{MESES[m['mes'].month - 1]} {m['mes'].year}", "vuelos": m["vuelos"],
                      "tiempo": tiempo_texto((m["s"] or 0) / 3600), "pct": round(100 * (m["s"] or 0) / maximo)}
                     for m in por_mes],
            puede_exportar=self.request.user.tiene_rol(*EXPORTAN),
        )
        return ctx


def _nombre_archivo(prefijo, filtro, extension):
    d = filtro.cleaned_data if filtro.is_bound and filtro.is_valid() else {}
    rango = "_".join(f"{d[k]:%Y%m%d}" for k in ("desde", "hasta") if d.get(k)) or timezone.localdate().strftime("%Y%m%d")
    return f"{prefijo}_{rango}.{extension}"


def _fila(op):
    local = timezone.localtime(op.inicio)
    return [local.strftime("%d-%m-%Y"), local.strftime("%H:%M"), str(op.piloto or "—"),
            op.aeronave.nombre if op.aeronave else op.serie_aeronave, op.serie_aeronave,
            round(op.duracion_s / 60, 1), round(op.distancia_m), round(op.altura_max_m, 1),
            f"{op.bateria_inicio_pct}–{op.bateria_fin_pct} %" if op.bateria_inicio_pct is not None else "—",
            op.mision, op.lugar, op.eventos.count()]


COLUMNAS = ["Fecha", "Hora", "Piloto", "Aeronave", "N.º de serie", "Duración (min)", "Distancia (m)",
            "Altura máx. (m)", "Batería", "Misión", "Lugar", "Avisos"]


class ExportarExcel(RolRequeridoMixin, View):
    """HU-19: listado de operaciones en Excel, con los filtros aplicados."""

    roles = EXPORTAN

    def get(self, request):
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        filtro, qs = filtrar(request.user, request.GET)
        libro = Workbook()
        hoja = libro.active
        hoja.title = "Operaciones"
        hoja.append([f"Operaciones de {request.user.empresa} · DroneLog Chile"])
        hoja.append([f"Generado el {timezone.localtime():%d-%m-%Y %H:%M} por {request.user.email}"])
        hoja.append([])
        hoja.append(COLUMNAS)
        hoja["A1"].font = Font(bold=True, size=13)
        for celda in hoja[4]:
            celda.font = Font(bold=True, color="FFFFFF")
            celda.fill = PatternFill("solid", fgColor="1B2433")
            celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for op in qs.prefetch_related("eventos"):
            hoja.append(_fila(op))
        t = totales(qs)
        hoja.append([])
        hoja.append(["Total", "", f"{t['vuelos']} vuelos", "", "", round(t["horas"] * 60, 1), round(t["km"] * 1000)])
        hoja.cell(hoja.max_row, 1).font = Font(bold=True)
        for i, ancho in enumerate([11, 7, 22, 18, 20, 10, 11, 10, 11, 30, 26, 8], start=1):
            hoja.column_dimensions[get_column_letter(i)].width = ancho
        hoja.freeze_panes = "A5"
        hoja.auto_filter.ref = f"A4:{get_column_letter(len(COLUMNAS))}{4 + qs.count()}"
        salida = BytesIO()
        libro.save(salida)
        respuesta = HttpResponse(salida.getvalue(), content_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))
        respuesta["Content-Disposition"] = f'attachment; filename="{_nombre_archivo("operaciones", filtro, "xlsx")}"'
        return respuesta


class BitacoraPDF(RolRequeridoMixin, View):
    """HU-20: bitácora de operaciones del período en PDF, lista para respaldar o entregar."""

    roles = EXPORTAN

    def get(self, request):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        filtro, qs = filtrar(request.user, request.GET)
        d = filtro.cleaned_data if filtro.is_bound and filtro.is_valid() else {}
        periodo = (f"{d['desde']:%d-%m-%Y}" if d.get("desde") else "inicio") + " al " + \
                  (f"{d['hasta']:%d-%m-%Y}" if d.get("hasta") else f"{timezone.localdate():%d-%m-%Y}")
        estilos = getSampleStyleSheet()
        chico = estilos["BodyText"].clone("chico", fontSize=7.5, leading=9)
        salida = BytesIO()
        empresa = request.user.empresa
        generado = timezone.localtime()

        def pie(lienzo, doc):
            lienzo.saveState()
            lienzo.setFont("Helvetica", 7.5)
            lienzo.setFillColor(colors.grey)
            lienzo.drawString(1.5 * cm, 1 * cm, f"DroneLog Chile · {empresa} · generado el {generado:%d-%m-%Y %H:%M}"
                                                f" por {request.user.email}")
            lienzo.drawRightString(landscape(A4)[0] - 1.5 * cm, 1 * cm, f"Página {doc.page}")
            lienzo.restoreState()

        doc = SimpleDocTemplate(salida, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                                topMargin=1.3 * cm, bottomMargin=1.6 * cm, title="Bitácora de operaciones",
                                author="DroneLog Chile")
        filtros = [f"Período: {periodo}"]
        if d.get("piloto"):
            filtros.append(f"Piloto: {d['piloto']}")
        if d.get("aeronave"):
            filtros.append(f"Aeronave: {d['aeronave'].nombre}")
        t = totales(qs)
        partes = [Paragraph(f"Bitácora de operaciones RPAS · {empresa}", estilos["Title"]),
                  Paragraph(" · ".join(filtros) + f" · RUT {empresa.rut}", estilos["Normal"]),
                  Paragraph(f"<b>{t['vuelos']}</b> vuelos · <b>{t['tiempo_texto']}</b> de vuelo · "
                            f"<b>{t['distancia_texto']}</b> recorridos · altura máxima <b>{t['altura_max']:.1f} m</b>",
                            estilos["Normal"]), Spacer(1, 8)]
        cabecera = ["Fecha", "Hora", "Piloto", "Aeronave", "N.º de serie", "Min", "Dist. (m)", "Alt. (m)",
                    "Batería", "Misión / lugar", "Avisos"]
        filas = [cabecera]
        for op in qs.prefetch_related("eventos"):
            f = _fila(op)
            mision = " · ".join(x for x in (op.mision, op.lugar) if x) or "—"
            filas.append(f[:9] + [Paragraph(mision, chico), f[11]])
        if len(filas) == 1:
            filas.append(["Sin operaciones en el período"] + [""] * 10)
        tabla = Table(filas, repeatRows=1, colWidths=[2 * cm, 1.2 * cm, 3.4 * cm, 3 * cm, 3.4 * cm, 1.2 * cm,
                                                    1.6 * cm, 1.4 * cm, 1.9 * cm, 6.2 * cm, 1.3 * cm])
        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B2433")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8),
            ("FONT", (0, 1), (-1, -1), "Helvetica", 7.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F5F8")]),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C8CCD4")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (5, 1), (7, -1), "RIGHT"),
        ]))
        partes.append(tabla)
        partes += [Spacer(1, 18), Paragraph(
            "Datos de vuelo obtenidos automáticamente de los registros DJI de cada aeronave; misión, lugar y "
            "observaciones ingresados por la empresa. Documento de respaldo generado por la plataforma.", chico)]
        doc.build(partes, onFirstPage=pie, onLaterPages=pie)
        respuesta = HttpResponse(salida.getvalue(), content_type="application/pdf")
        respuesta["Content-Disposition"] = f'attachment; filename="{_nombre_archivo("bitacora", filtro, "pdf")}"'
        return respuesta
