"""Ayuda integrada por rol y objetos de base de datos (vista, función y disparador)."""
import unittest
from datetime import date

from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Rol
from operaciones.consultas import resumen_empresa
from operaciones.ingesta import recibir_registro
from operaciones.models import AuditoriaOperacion, Operacion

from .utilidades import CLAVE, Escenario, archivo_txt, lector_demo

ES_POSTGRES = connection.vendor == "postgresql"


class AyudaTest(TestCase):
    """Manual de usuario dentro de la aplicación, con contenido según el rol."""

    def setUp(self):
        self.e = Escenario()

    def _ayuda(self, usuario):
        self.client.login(email=usuario.email, password=CLAVE)
        return self.client.get(reverse("ayuda"))

    def test_requiere_sesion(self):
        r = self.client.get(reverse("ayuda"))
        self.assertRedirects(r, f"{reverse('login')}?next={reverse('ayuda')}")

    def test_admin_empresa_ve_flota_y_sincronizacion(self):
        r = self._ayuda(self.e.admin_a)
        self.assertContains(r, 'id="tema-flota"')
        self.assertContains(r, 'id="tema-sincronizacion"')
        self.assertNotContains(r, 'id="tema-empresas"')

    def test_piloto_no_ve_temas_de_administracion(self):
        r = self._ayuda(self.e.piloto_a)
        self.assertContains(r, 'id="tema-registros"')
        self.assertNotContains(r, 'id="tema-usuarios"')
        self.assertNotContains(r, 'id="tema-flota"')

    def test_admin_plataforma_ve_alta_de_empresas(self):
        self.assertContains(self._ayuda(self.e.plataforma), 'id="tema-empresas"')

    def test_visualizador_solo_lectura(self):
        r = self._ayuda(self.e.visual_a)
        self.assertContains(r, 'id="tema-panel"')
        self.assertNotContains(r, 'id="tema-sincronizacion"')

    def test_enlace_contextual_desde_cada_pantalla(self):
        self.client.login(email=self.e.admin_a.email, password=CLAVE)
        r = self.client.get(reverse("aeronaves"))
        self.assertContains(r, f'href="{reverse("ayuda")}#tema-flota"')


class ObjetosBaseDatosTest(TestCase):
    """Operaciones de datos en la propia base: resumen, integridad y auditoría."""

    def setUp(self):
        self.e = Escenario()
        registro = recibir_registro(self.e.piloto_a, archivo_txt(), lector=lector_demo)
        self.op = Operacion.objects.get(registro=registro)

    def test_resumen_de_la_empresa(self):
        r = resumen_empresa(self.e.a)
        self.assertEqual(r["vuelos"], 1)
        self.assertEqual(r["aeronaves"], 1)
        self.assertAlmostEqual(float(r["horas"]), self.op.duracion_s / 3600, places=2)
        self.assertEqual(resumen_empresa(self.e.b)["vuelos"], 0)

    def test_resumen_respeta_el_rango_de_fechas(self):
        self.assertEqual(resumen_empresa(self.e.a, date(2000, 1, 1), date(2000, 12, 31))["vuelos"], 0)

    def test_panel_muestra_horas_voladas(self):
        self.client.login(email=self.e.admin_a.email, password=CLAVE)
        self.assertContains(self.client.get(reverse("inicio")), "recorridos con 1 aeronave")

    def test_textos_de_tiempo_y_distancia(self):
        from operaciones.consultas import distancia_texto, tiempo_texto
        self.assertEqual((tiempo_texto(0.5), tiempo_texto(3.2)), ("30 min", "3 h 12 min"))
        self.assertEqual((distancia_texto(0.25), distancia_texto(12.34)), ("250 m", "12,3 km"))

    @unittest.skipUnless(ES_POSTGRES, "el disparador existe solo en PostgreSQL")
    def test_disparador_impide_alterar_datos_del_registro(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Operacion.objects.filter(pk=self.op.pk).update(duracion_s=1)
        self.op.refresh_from_db()
        self.assertNotEqual(self.op.duracion_s, 1)

    @unittest.skipUnless(ES_POSTGRES, "el disparador existe solo en PostgreSQL")
    def test_disparador_audita_campos_editables(self):
        Operacion.objects.filter(pk=self.op.pk).update(mision="Inspección de línea eléctrica")
        fila = AuditoriaOperacion.objects.get(operacion=self.op)
        self.assertEqual((fila.campo, fila.valor_anterior, fila.valor_nuevo),
                         ("mision", "", "Inspección de línea eléctrica"))

    @unittest.skipUnless(ES_POSTGRES, "la vista existe solo en PostgreSQL")
    def test_vista_resumen_mensual(self):
        with connection.cursor() as c:
            c.execute("SELECT empresa_id, vuelos FROM vw_resumen_operaciones")
            self.assertEqual(c.fetchall(), [(self.e.a.pk, 1)])
