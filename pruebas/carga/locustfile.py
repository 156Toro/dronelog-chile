"""Prueba de carga de DroneLog Chile (plan de pruebas, nivel no funcional).

Uso (con la aplicación y los datos de demostración levantados):

    pip install locust
    locust -f pruebas/carga/locustfile.py --host http://localhost:8000 \
           --headless -u 50 -r 5 -t 2m --csv resultados

Perfiles:
- JefaturaWeb: el administrador de empresa revisa el inicio, el panel consolidado, las operaciones con filtros,
  el detalle con mapa, los registros, las descargas Excel/PDF y la ayuda.
- ClienteSync: el cliente de sincronización consulta la API con su token.
Criterio de aceptación: percentil 95 < 1 s y 0 % de errores con 50 usuarios concurrentes.
"""
import os
import re

from locust import HttpUser, between, task

CLAVE = os.environ.get("DRONELOG_DEMO_PASSWORD", "DroneLog2026!")


class JefaturaWeb(HttpUser):
    weight = 3
    wait_time = between(1, 3)

    def on_start(self):
        pagina = self.client.get("/ingresar/", name="/ingresar/ [GET]")
        csrf = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', pagina.text).group(1)
        self.client.post("/ingresar/", {"username": "admin@vigilance.cl", "password": CLAVE,
                                        "csrfmiddlewaretoken": csrf},
                         headers={"Referer": self.host + "/ingresar/"}, name="/ingresar/ [POST]")
        detalle = re.search(r'href="(/registros/\d+/)"', self.client.get("/registros/").text)
        self.detalle = detalle.group(1) if detalle else None
        op = re.search(r'href="(/operaciones/\d+/)"', self.client.get("/operaciones/").text)
        self.operacion = op.group(1) if op else None

    @task(4)
    def panel(self):
        self.client.get("/", name="/ (panel)")

    @task(3)
    def registros(self):
        self.client.get("/registros/")

    @task(2)
    def detalle(self):
        if self.detalle:
            self.client.get(self.detalle, name="/registros/[id]/")

    @task(3)
    def panel_consolidado(self):
        self.client.get("/panel/?desde=2026-11-01&hasta=2026-12-31", name="/panel/ (filtrado)")

    @task(3)
    def operaciones(self):
        self.client.get("/operaciones/")

    @task(2)
    def detalle_operacion(self):
        if self.operacion:
            self.client.get(self.operacion, name="/operaciones/[id]/ (mapa)")

    @task(1)
    def exportar(self):
        self.client.get("/operaciones/excel/", name="/operaciones/excel/")
        self.client.get("/operaciones/bitacora.pdf", name="/operaciones/bitacora.pdf")

    @task(1)
    def ayuda(self):
        self.client.get("/ayuda/")


class ClienteSync(HttpUser):
    weight = 1
    wait_time = between(2, 5)

    def on_start(self):
        r = self.client.post("/api/v1/token/", {"username": "piloto@vigilance.cl", "password": CLAVE})
        self.client.headers["Authorization"] = f"Token {r.json()['token']}"

    @task
    def listar(self):
        self.client.get("/api/v1/registros/")

    @task
    def salud(self):
        self.client.get("/salud/")
