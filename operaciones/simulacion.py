"""Vuelos simulados para demostración (`cargar_demo --simulados N`).

Los registros DJI de prueba del proyecto se tomaron bajo techo y no traen posición GPS. Para
mostrar el mapa del recorrido y el panel con varios meses de actividad, este módulo genera vuelos
al aire libre con trayectorias plausibles. Cada vuelo queda marcado como «simulado» en sus
observaciones y su registro, para que nunca se confunda con un vuelo real.
"""
import math
import random
from datetime import datetime, timedelta

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from flota.models import Aeronave, Bateria, Piloto

from .models import EventoVuelo, Operacion, PuntoTrayectoria, RegistroVuelo

# Faena de referencia (ficticia) en la zona central de Chile
BASE = (-33.3995, -70.5460)
MISIONES = [("Ronda perimetral nocturna", "Perímetro norte"), ("Inspección de cercos", "Sector acopio"),
            ("Verificación de alarma", "Portería 2"), ("Ronda perimetral", "Perímetro sur"),
            ("Inspección de techumbres", "Bodegas")]
AVISOS = ["Viento fuerte. Vuele con precaución.", "Batería baja. Regrese al punto de origen.",
          "Señal GPS débil.", "Interferencia en la señal del control remoto."]


def _trayectoria(rnd, duracion_s, radio_m):
    """Ronda perimetral: despega en la base, recorre un polígono irregular y vuelve a aterrizar."""
    lat0, lon0 = BASE[0] + rnd.uniform(-.002, .002), BASE[1] + rnd.uniform(-.002, .002)
    m_lat, m_lon = 1 / 111_320, 1 / (111_320 * math.cos(math.radians(lat0)))
    lados = rnd.randint(5, 8)
    giro = rnd.uniform(0, 2 * math.pi)
    vertices = [(0.0, 0.0)] + [(radio_m * rnd.uniform(.7, 1.1) * math.cos(giro + 2 * math.pi * k / lados) * 1.4,
                                radio_m * rnd.uniform(.7, 1.1) * math.sin(giro + 2 * math.pi * k / lados))
                               for k in range(lados)] + [(0.0, 0.0)]
    largos = [math.dist(a, b) for a, b in zip(vertices, vertices[1:])]
    total = sum(largos)
    altura_crucero = rnd.choice([40, 60, 80, 100])
    puntos, n = [], int(duracion_s)
    for i in range(n + 1):
        f = i / n
        d, k = f * total, 0
        while k < len(largos) - 1 and d > largos[k]:
            d -= largos[k]
            k += 1
        (x1, y1), (x2, y2) = vertices[k], vertices[k + 1]
        t = min(1, d / largos[k]) if largos[k] else 0
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        subida = min(1, f / .06, (1 - f) / .06)
        puntos.append({"segundo": float(i), "latitud": lat0 + y * m_lat, "longitud": lon0 + x * m_lon,
                       "altura_m": round(altura_crucero * subida + (rnd.uniform(-.4, .4) if subida == 1 else 0), 1),
                       "bateria_pct": None})
    return puntos


@transaction.atomic
def crear_vuelos_simulados(empresa, usuario, aeronave, cantidad, semilla=2026):
    rnd = random.Random(semilla)
    naves = [aeronave] + list(Aeronave.objects.filter(empresa=empresa).exclude(pk=aeronave.pk))
    if len(naves) == 1:
        naves.append(Aeronave.objects.get_or_create(numero_serie="1581F6Z9C23SIM", defaults={
            "empresa": empresa, "nombre": "Mini 4 T02", "modelo": "DJI Mini 4 Pro"})[0])
    pilotos = list(Piloto.objects.filter(empresa=empresa))
    if len(pilotos) == 1:
        pilotos.append(Piloto.objects.get_or_create(empresa=empresa, rut="15555555-5", defaults={
            "nombre": "Piloto Turno Noche", "credencial_dgac": "DGAC-RPAS-0002",
            "vencimiento_credencial": datetime(2027, 6, 30).date()})[0])
    baterias = list(Bateria.objects.filter(empresa=empresa))
    creados = 0
    inicio_serie = timezone.make_aware(datetime(2026, 10, 27, 21, 0))
    for i in range(cantidad):
        huella = f"simulado{i:03d}".ljust(64, "0")
        if RegistroVuelo.objects.filter(empresa=empresa, huella_sha256=huella).exists():
            continue
        inicio = inicio_serie + timedelta(days=i * 4 + rnd.randint(0, 2), hours=rnd.randint(0, 6),
                                          minutes=rnd.randint(0, 59))
        duracion = rnd.randint(8, 24) * 60 + rnd.randint(0, 59)
        puntos = _trayectoria(rnd, duracion, rnd.randint(120, 260))
        bat_ini, bat_fin = rnd.randint(92, 100), rnd.randint(18, 45)
        for p in puntos:
            p["bateria_pct"] = round(bat_ini - (bat_ini - bat_fin) * p["segundo"] / duracion)
        distancia = sum(math.dist((a["latitud"] * 111_320, a["longitud"] * 93_000),
                                  (b["latitud"] * 111_320, b["longitud"] * 93_000)) for a, b in zip(puntos, puntos[1:]))
        mision, lugar = rnd.choice(MISIONES)
        nombre = f"DJIFlightRecord_{inicio:%Y-%m-%d_[%H-%M-%S]}.txt"
        registro = RegistroVuelo(empresa=empresa, enviado_por=usuario, nombre_original=f"SIMULADO_{nombre}",
                                 tamano_bytes=0, huella_sha256=huella, estado=RegistroVuelo.PROCESADO,
                                 version_formato=14, procesado_en=inicio + timedelta(seconds=duracion + 300))
        registro.archivo.save(f"simulado{i}.txt", ContentFile(b"vuelo simulado para demostracion"), save=True)
        nave = naves[i % len(naves)]
        op = Operacion.objects.create(
            empresa=empresa, registro=registro, aeronave=nave, piloto=pilotos[i % len(pilotos)],
            bateria=baterias[0] if baterias and nave == aeronave else None, modelo_aeronave=nave.modelo,
            serie_aeronave=nave.numero_serie, serie_bateria=baterias[0].numero_serie if baterias else "",
            inicio=inicio, fin=inicio + timedelta(seconds=duracion), duracion_s=duracion,
            distancia_m=round(distancia), altura_max_m=max(p["altura_m"] for p in puntos),
            velocidad_max_ms=round(rnd.uniform(8, 15), 1), bateria_inicio_pct=bat_ini, bateria_fin_pct=bat_fin,
            latitud_inicio=puntos[0]["latitud"], longitud_inicio=puntos[0]["longitud"], mision=mision, lugar=lugar,
            observaciones="Vuelo simulado para demostración (no proviene de un registro DJI real).")
        PuntoTrayectoria.objects.bulk_create(PuntoTrayectoria(operacion=op, **p) for p in puntos)
        for _ in range(rnd.randint(0, 2)):
            EventoVuelo.objects.create(operacion=op, segundo=rnd.randint(30, duracion - 30),
                                       tipo=rnd.choice([EventoVuelo.AVISO, EventoVuelo.ADVERTENCIA]),
                                       mensaje=rnd.choice(AVISOS))
        creados += 1
    return creados
