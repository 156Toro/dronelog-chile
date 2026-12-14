"""Pruebas de integración de los Sprints 2 y 3 (HU-12 a HU-20): consulta, mapa, datos de la operación,
panel, filtros, rol visualizador y exportaciones."""
from datetime import datetime, timedelta
from unittest import mock

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from flota.models import Aeronave, Piloto
from operaciones.models import EventoVuelo, Operacion, PuntoTrayectoria, RegistroVuelo

from .utilidades import Escenario, archivo_txt, lector_demo

LECTOR = "operaciones.ingesta.dji.leer_registro"


def crear_operacion(e, empresa, inicio, aeronave=None, piloto=None, minutos=10, metros=1200, n=1, gps=True):
    """Operación con trayectoria GPS, como la crearía la ingesta a partir de un vuelo al aire libre."""
    registro = RegistroVuelo.objects.create(
        empresa=empresa, enviado_por=e.piloto_a if empresa == e.a else e.piloto_b,
        archivo="registros/prueba.txt", nombre_original=f"DJIFlightRecord_{inicio:%Y-%m-%d}_{n}.txt",
        tamano_bytes=1000, huella_sha256=f"h{n}".ljust(64, "0"), estado=RegistroVuelo.PROCESADO)
    op = Operacion.objects.create(
        empresa=empresa, registro=registro, aeronave=aeronave, piloto=piloto, modelo_aeronave="DJI Mavic 3",
        serie_aeronave=aeronave.numero_serie if aeronave else "SERIE-X", inicio=inicio,
        fin=inicio + timedelta(minutes=minutos), duracion_s=minutos * 60, distancia_m=metros, altura_max_m=80,
        velocidad_max_ms=12, bateria_inicio_pct=100, bateria_fin_pct=40, latitud_inicio=-33.45 if gps else None,
        longitud_inicio=-70.66 if gps else None)
    if gps:
        PuntoTrayectoria.objects.bulk_create(
            PuntoTrayectoria(operacion=op, segundo=i * 10, latitud=-33.45 + i * 1e-4, longitud=-70.66 + i * 1e-4,
                             altura_m=min(80, i * 8), bateria_pct=100 - i) for i in range(30))
    EventoVuelo.objects.create(operacion=op, segundo=42, tipo=EventoVuelo.ADVERTENCIA, mensaje="Viento fuerte")
    return op


def fecha(d, m, h=10):
    return timezone.make_aware(datetime(2026, m, d, h, 0))


class ConOperaciones(TestCase):
    def setUp(self):
        self.e = e = Escenario()
        self.nave2 = Aeronave.objects.create(empresa=e.a, nombre="Mini 4 T02", modelo="DJI Mini 4 Pro",
                                             numero_serie="1581F6Z9C23")
        self.piloto2 = Piloto.objects.create(empresa=e.a, nombre="Piloto Dos", rut="11111111-1",
                                             credencial_dgac="DGAC-0002", vencimiento_credencial="2027-06-30")
        self.op1 = crear_operacion(e, e.a, fecha(3, 11), e.aeronave, e.ficha_piloto, minutos=20, metros=3000, n=1)
        self.op2 = crear_operacion(e, e.a, fecha(20, 11), self.nave2, self.piloto2, minutos=15, metros=1500, n=2)
        self.op3 = crear_operacion(e, e.a, fecha(5, 12), e.aeronave, e.ficha_piloto, minutos=25, metros=2500, n=3)
        nave_b = Aeronave.objects.create(empresa=e.b, nombre="Otra", modelo="DJI", numero_serie="BBB")
        self.op_b = crear_operacion(e, e.b, fecha(6, 12), nave_b, None, n=4)


# ------------------------------------------------------------------ Sprint 2
class ListadoOperacionesTest(ConOperaciones):
    """HU-12: listado de operaciones de la empresa."""

    def test_admin_ve_solo_las_operaciones_de_su_empresa(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("operaciones"))
        self.assertEqual(set(r.context["object_list"]), {self.op1, self.op2, self.op3})
        self.assertContains(r, "Mini 4 T02")

    def test_orden_del_mas_reciente_al_mas_antiguo(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("operaciones"))
        self.assertEqual(list(r.context["object_list"]), [self.op3, self.op2, self.op1])

    def test_piloto_ve_solo_sus_vuelos(self):
        self.client.force_login(self.e.piloto_a)
        r = self.client.get(reverse("operaciones"))
        self.assertTrue(set(r.context["object_list"]) <= {self.op1, self.op2, self.op3})
        self.op2.registro.enviado_por = self.e.admin_a
        self.op2.registro.save()
        r = self.client.get(reverse("operaciones"))
        self.assertNotIn(self.op2, r.context["object_list"])

    def test_admin_de_plataforma_no_consulta_operaciones(self):
        self.client.force_login(self.e.plataforma)
        self.assertEqual(self.client.get(reverse("operaciones")).status_code, 403)

    def test_requiere_sesion(self):
        self.assertEqual(self.client.get(reverse("operaciones")).status_code, 302)


class DetalleOperacionTest(ConOperaciones):
    """HU-13 y HU-14: detalle del vuelo y recorrido en el mapa."""

    def test_detalle_muestra_datos_y_avisos(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("operacion_detalle", args=[self.op1.pk]))
        self.assertContains(r, "20 min 00 s")
        self.assertContains(r, "Viento fuerte")
        self.assertContains(r, "100 % → 40 %")

    def test_entrega_la_trayectoria_para_el_mapa(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("operacion_detalle", args=[self.op1.pk]))
        self.assertEqual(len(r.context["trayectoria"]), 30)
        self.assertEqual(r.context["trayectoria"][0], [-33.45, -70.66])
        self.assertContains(r, 'id="trayectoria"')
        self.assertContains(r, "leaflet.js")

    def test_vuelo_sin_gps_no_tiene_trayectoria(self):
        op = crear_operacion(self.e, self.e.a, fecha(7, 12), self.e.aeronave, n=9, gps=False)
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("operacion_detalle", args=[op.pk]))
        self.assertEqual(r.context["trayectoria"], [])

    def test_trayectoria_larga_se_reduce(self):
        PuntoTrayectoria.objects.bulk_create(
            PuntoTrayectoria(operacion=self.op2, segundo=1000 + i, latitud=-33, longitud=-70, altura_m=5)
            for i in range(4000))
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("operacion_detalle", args=[self.op2.pk]))
        self.assertLessEqual(len(r.context["perfil"]), 3000)
        self.assertEqual(r.context["n_puntos"], 4030)

    def test_otra_empresa_no_ve_el_detalle(self):
        self.client.force_login(self.e.admin_b)
        self.assertEqual(self.client.get(reverse("operacion_detalle", args=[self.op1.pk])).status_code, 404)


class DatosOperacionTest(ConOperaciones):
    """HU-15: misión, lugar y observaciones; los datos del vuelo no se pueden modificar."""

    def test_admin_completa_mision_y_observaciones(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.post(reverse("operacion_datos", args=[self.op1.pk]), {
            "mision": "Ronda perimetral", "lugar": "Faena norte", "observaciones": "Sin novedad"})
        self.assertRedirects(r, reverse("operacion_detalle", args=[self.op1.pk]))
        self.op1.refresh_from_db()
        self.assertEqual((self.op1.mision, self.op1.lugar), ("Ronda perimetral", "Faena norte"))

    def test_no_se_pueden_modificar_los_datos_del_vuelo(self):
        self.client.force_login(self.e.admin_a)
        self.client.post(reverse("operacion_datos", args=[self.op1.pk]), {
            "mision": "x", "duracion_s": 1, "altura_max_m": 1, "inicio": "2020-01-01 00:00"})
        self.op1.refresh_from_db()
        self.assertEqual((self.op1.duracion_s, self.op1.altura_max_m), (1200, 80))

    def test_piloto_y_visualizador_no_editan(self):
        for u in (self.e.piloto_a, self.e.visual_a):
            self.client.force_login(u)
            self.assertEqual(self.client.get(reverse("operacion_datos", args=[self.op1.pk])).status_code, 403)

    def test_admin_no_edita_operacion_de_otra_empresa(self):
        self.client.force_login(self.e.admin_b)
        r = self.client.post(reverse("operacion_datos", args=[self.op1.pk]), {"mision": "intruso"})
        self.assertEqual(r.status_code, 404)


class FlujoCompletoTest(TestCase):
    """De la API a la pantalla: un registro enviado aparece en el listado y en el detalle."""

    def test_registro_enviado_aparece_en_operaciones(self):
        e = Escenario()
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Token {e.token(e.piloto_a)}")
        with mock.patch(LECTOR, side_effect=lector_demo):
            api.post(reverse("api_registros"), {"archivo": archivo_txt()}, format="multipart")
        self.client.force_login(e.admin_a)
        r = self.client.get(reverse("operaciones"))
        op = r.context["object_list"][0]
        self.assertEqual(op.aeronave, e.aeronave)
        r = self.client.get(reverse("operacion_detalle", args=[op.pk]))
        self.assertContains(r, "0 min 58 s")


# ------------------------------------------------------------------ Sprint 3
class PanelTest(ConOperaciones):
    """HU-16: panel con vuelos y horas por período, piloto y aeronave."""

    def test_totales_de_la_empresa(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("panel"))
        t = r.context["total"]
        self.assertEqual(t["vuelos"], 3)
        self.assertEqual(t["tiempo_texto"], "1 h 00 min")
        self.assertEqual(t["distancia_texto"], "7,0 km")

    def test_agrupa_por_piloto_aeronave_y_mes(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("panel"))
        pilotos = {f["nombre"]: f["vuelos"] for f in r.context["por_piloto"]}
        self.assertEqual(pilotos, {"Piloto A": 2, "Piloto Dos": 1})
        naves = {f["nombre"]: f["tiempo"] for f in r.context["por_aeronave"]}
        self.assertEqual(naves, {"Mavic 3 T01": "45 min", "Mini 4 T02": "15 min"})
        self.assertEqual([m["nombre"] for m in r.context["por_mes"]], ["nov 2026", "dic 2026"])
        self.assertEqual(r.context["por_piloto"][0]["pct"], 100)

    def test_no_mezcla_otra_empresa(self):
        self.client.force_login(self.e.admin_b)
        self.assertEqual(self.client.get(reverse("panel")).context["total"]["vuelos"], 1)

    def test_empresa_sin_vuelos(self):
        Operacion.objects.filter(empresa=self.e.a).delete()
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("panel"))
        self.assertEqual(r.context["total"]["vuelos"], 0)
        self.assertContains(r, "Sin vuelos para estos filtros")


class FiltrosTest(ConOperaciones):
    """HU-17: filtrar por fecha, piloto y aeronave, en el listado y en el panel."""

    def setUp(self):
        super().setUp()
        self.client.force_login(self.e.admin_a)

    def ids(self, url="operaciones", **params):
        r = self.client.get(reverse(url), params)
        return {o.pk for o in r.context["object_list"]} if url == "operaciones" else r.context["total"]["vuelos"]

    def test_por_rango_de_fechas(self):
        self.assertEqual(self.ids(desde="2026-11-01", hasta="2026-11-30"), {self.op1.pk, self.op2.pk})
        self.assertEqual(self.ids(desde="2026-12-01"), {self.op3.pk})

    def test_por_piloto_y_aeronave(self):
        self.assertEqual(self.ids(piloto=self.piloto2.pk), {self.op2.pk})
        self.assertEqual(self.ids(aeronave=self.e.aeronave.pk), {self.op1.pk, self.op3.pk})
        self.assertEqual(self.ids(aeronave=self.e.aeronave.pk, hasta="2026-11-30"), {self.op1.pk})

    def test_panel_respeta_los_filtros(self):
        self.assertEqual(self.ids("panel", piloto=self.e.ficha_piloto.pk), 2)

    def test_rango_invertido_muestra_error_y_no_filtra(self):
        r = self.client.get(reverse("operaciones"), {"desde": "2026-12-31", "hasta": "2026-01-01"})
        self.assertContains(r, "no puede ser posterior")
        self.assertEqual(len(r.context["object_list"]), 3)

    def test_no_acepta_piloto_de_otra_empresa(self):
        ajeno = Piloto.objects.create(empresa=self.e.b, nombre="Ajeno", rut="22222222-2",
                                      credencial_dgac="X", vencimiento_credencial="2027-01-01")
        r = self.client.get(reverse("operaciones"), {"piloto": ajeno.pk})
        self.assertIn("piloto", r.context["filtro"].errors)


class VisualizadorTest(ConOperaciones):
    """HU-18: el visualizador consulta operaciones y el panel, sin poder modificarlos."""

    def setUp(self):
        super().setUp()
        self.client.force_login(self.e.visual_a)

    def test_consulta_panel_listado_y_detalle(self):
        for url in (reverse("panel"), reverse("operaciones"), reverse("operacion_detalle", args=[self.op1.pk])):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_no_ve_boton_de_edicion_ni_puede_editar(self):
        r = self.client.get(reverse("operacion_detalle", args=[self.op1.pk]))
        self.assertNotContains(r, reverse("operacion_datos", args=[self.op1.pk]))
        r = self.client.post(reverse("operacion_datos", args=[self.op1.pk]), {"mision": "x"})
        self.assertEqual(r.status_code, 403)

    def test_no_accede_a_flota_usuarios_ni_registros(self):
        for nombre in ("pilotos", "aeronaves", "usuarios", "registros", "token"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 403, nombre)


class ExportarExcelTest(ConOperaciones):
    """HU-19: exportar el listado de operaciones a Excel."""

    def libro(self, usuario, **params):
        from io import BytesIO

        from openpyxl import load_workbook
        self.client.force_login(usuario)
        r = self.client.get(reverse("operaciones_excel"), params)
        self.assertEqual(r.status_code, 200)
        self.assertIn("spreadsheetml", r["Content-Type"])
        return r, load_workbook(BytesIO(r.content)).active

    def test_descarga_con_columnas_y_totales(self):
        r, hoja = self.libro(self.e.admin_a)
        self.assertIn('filename="operaciones_', r["Content-Disposition"])
        self.assertEqual(hoja["A4"].value, "Fecha")
        self.assertEqual(hoja.max_row, 4 + 3 + 2)
        self.assertEqual(hoja["A5"].value, "05-12-2026")
        self.assertEqual(hoja.cell(hoja.max_row, 3).value, "3 vuelos")

    def test_respeta_filtros_y_nombra_el_archivo_con_el_rango(self):
        r, hoja = self.libro(self.e.admin_a, desde="2026-11-01", hasta="2026-11-30")
        self.assertIn("operaciones_20261101_20261130.xlsx", r["Content-Disposition"])
        self.assertEqual(hoja.cell(hoja.max_row, 3).value, "2 vuelos")

    def test_visualizador_exporta_y_piloto_no(self):
        self.libro(self.e.visual_a)
        self.client.force_login(self.e.piloto_a)
        self.assertEqual(self.client.get(reverse("operaciones_excel")).status_code, 403)

    def test_no_incluye_otra_empresa(self):
        _, hoja = self.libro(self.e.admin_b)
        self.assertEqual(hoja.cell(hoja.max_row, 3).value, "1 vuelos")


class BitacoraPDFTest(ConOperaciones):
    """HU-20: descargar en PDF la bitácora de un período."""

    def test_genera_pdf_del_periodo(self):
        self.client.force_login(self.e.admin_a)
        r = self.client.get(reverse("bitacora_pdf"), {"desde": "2026-11-01", "hasta": "2026-12-31"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))
        self.assertIn("bitacora_20261101_20261231.pdf", r["Content-Disposition"])

    def test_periodo_sin_vuelos_igual_genera_documento(self):
        self.client.force_login(self.e.visual_a)
        r = self.client.get(reverse("bitacora_pdf"), {"desde": "2020-01-01", "hasta": "2020-01-31"})
        self.assertTrue(r.content.startswith(b"%PDF"))

    def test_piloto_no_descarga(self):
        self.client.force_login(self.e.piloto_a)
        self.assertEqual(self.client.get(reverse("bitacora_pdf")).status_code, 403)


class DatosDemostracionTest(TestCase):
    """`cargar_demo --simulados`: vuelos simulados con GPS, marcados como tales e idempotentes."""

    def test_crea_vuelos_simulados_marcados(self):
        from django.core.management import call_command
        call_command("cargar_demo", "--simulados", "3", stdout=open("/dev/null", "w"))
        call_command("cargar_demo", "--simulados", "3", stdout=open("/dev/null", "w"))
        simulados = Operacion.objects.filter(registro__nombre_original__startswith="SIMULADO_")
        self.assertEqual(simulados.count(), 3)
        op = simulados.first()
        self.assertIn("simulado", op.observaciones)
        self.assertGreater(op.puntos.count(), 100)
        self.assertGreater(op.distancia_m, 0)


class CoherenciaTotalesTest(ConOperaciones):
    """OE4: los totales del panel y de los reportes coinciden con los que calcula la base de datos."""

    def test_panel_excel_y_funcion_de_la_base_coinciden(self):
        from io import BytesIO

        from openpyxl import load_workbook

        from operaciones.consultas import resumen_empresa
        base = resumen_empresa(self.e.a)  # en PostgreSQL usa fn_resumen_empresa
        self.client.force_login(self.e.admin_a)
        panel = self.client.get(reverse("panel")).context["total"]
        hoja = load_workbook(BytesIO(self.client.get(reverse("operaciones_excel")).content)).active
        fila = [c.value for c in hoja[hoja.max_row]]
        self.assertEqual(panel["vuelos"], base["vuelos"])
        self.assertEqual(fila[2], f"{base['vuelos']} vuelos")
        self.assertAlmostEqual(panel["horas"], float(base["horas"]), places=2)
        self.assertAlmostEqual(fila[5] / 60, float(base["horas"]), places=2)
        self.assertAlmostEqual(fila[6] / 1000, float(base["km"]), places=2)
