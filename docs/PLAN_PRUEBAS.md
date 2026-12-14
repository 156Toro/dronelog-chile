# Plan de pruebas · DroneLog Chile v1.0.0

| Nivel | Qué verifica | Herramienta | Cuándo | Criterio de aprobación |
|---|---|---|---|---|
| Unitarias | Reglas aisladas (RUT, huella, lector DJI, textos) | `django.test` | Cada push | 100 % aprobadas |
| Integración | HTTP → vista/API → servicio → base de datos | `django.test`, `APIClient` | Cada push (PostgreSQL 16 en GitHub Actions) | 100 % aprobadas, cobertura ≥ 90 % |
| Base de datos | Vista, función y disparador en PostgreSQL | `django.test` (se omiten en SQLite) | Cada push | 100 % aprobadas |
| Funcionales | Criterios de aceptación de cada HU | Casos de prueba CP por HU | Fin de cada Sprint | Todos los criterios *Must* cumplidos |
| Carga | Tiempo de respuesta con 50 usuarios | Locust (`pruebas/carga/`) | Fin de cada Sprint | p95 < 1 s y 0 % de errores |
| Aceptación | Uso real por Vigilance SpA | Guion de validación y acta | Cierre del Sprint 3 | Acta firmada por el cliente |

## Resultados del Sprint 1 (v0.5.1)

- 66 pruebas automatizadas, todas aprobadas en PostgreSQL 16; cobertura 96 %.
- Prueba de carga: 2.040 solicitudes en 90 s, 0 errores, p95 22 ms.

## Resultados de los Sprints 2 y 3 (v1.0.0)

- 102 pruebas automatizadas (36 nuevas para HU-12 a HU-20 y la coherencia de totales), todas aprobadas en PostgreSQL 16; cobertura 97 %.
- Prueba de carga con el perfil ampliado (panel filtrado, listado, detalle con mapa, Excel y PDF):
  2.132 solicitudes en 90 s con 50 usuarios, 0 errores, mediana 22 ms, p95 160 ms (criterio: p95 < 1 s).
- Pruebas de aceptación con el cliente: guion CP-01 a CP-12 (tesis, Anexo G) sobre la versión desplegada.

## Ejecución

```bash
DJANGO_SETTINGS_MODULE=dronelog.settings.pruebas coverage run manage.py test pruebas -v 2 && coverage report
pip install locust && locust -f pruebas/carga/locustfile.py --host http://localhost:8000 --headless -u 50 -r 5 -t 90s
```
