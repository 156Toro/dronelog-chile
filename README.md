# DroneLog Chile

Plataforma web multiempresa que registra automáticamente las operaciones con drones DJI a partir de los
registros de vuelo (FlightRecord) que genera la app DJI Fly. Prototipo académico del Proyecto de Título de
Ingeniería en Computación e Informática, Universidad Andrés Bello. Autor: Jorge Toro Villagra.

**Versión actual:** v0.5.1 · Incremento 2 (Sprint 1, HU-01 a HU-11) con ayuda integrada. Ver [notas de la versión](docs/RELEASE_NOTES.md).

## Cómo funciona

```
DJI Fly (control) ──► cliente_sync ──HTTPS──► API REST (Django REST Framework)
                                                   │
                                       dji-parser (Rust) descifra con la App Key de DJI
                                                   │
                                   Operación + trayectoria + avisos ──► PostgreSQL
                                                   │
                                     Web (Django + Bootstrap) por empresa y rol
```

## Estructura

| Carpeta | Contenido |
|---|---|
| `cuentas/` | Empresas, roles, usuarios, ingreso y aislamiento por empresa (HU-01 a HU-04) |
| `flota/` | Pilotos, aeronaves y baterías (HU-05 a HU-07) |
| `operaciones/` | API de recepción, lector DJI, ingesta y pantalla de registros (HU-08 a HU-11) |
| `herramientas/dji-parser/` | Lector de registros DJI en Rust, basado en la biblioteca abierta `dji-log-parser` |
| `cliente_sync/` | Cliente de sincronización que envía los registros desde la carpeta de DJI Fly |
| `ayuda/` | Manual de usuario integrado en la aplicación, según el rol, con recorrido en video |
| `pruebas/` | Pruebas unitarias, de integración y de carga (`pruebas/carga/`) |
| `docs/` | Instalación, procedimientos operativos, monitorización, plan de pruebas y trazabilidad |
| `dronelog/settings/` | Configuración por ambiente: `desarrollo`, `pruebas`, `produccion` |

## Documentación

- [Instalación y ambientes](docs/INSTALACION.md)
- [Notas de la versión (línea base)](docs/RELEASE_NOTES.md)
- [Trazabilidad requerimiento → código → prueba](docs/TRAZABILIDAD.md)

## Inicio rápido (desarrollo)

```bash
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py cargar_demo --simulados 12   # Vigilance SpA: usuarios, flota, 2 vuelos reales y 12 simulados con GPS
python manage.py runserver
```

Ingresa en http://127.0.0.1:8000 con `admin@vigilance.cl` y la contraseña `DroneLog2026!`.
