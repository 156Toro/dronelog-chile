# Manual de monitorización · DroneLog Chile v1.0.0

## 1. Qué se vigila

| Indicador | Cómo se obtiene | Umbral de alerta |
|---|---|---|
| Disponibilidad | `GET /salud/` cada 1 min (Render health check y monitor externo) | 2 fallos seguidos |
| Base de datos | Campo `base_datos` de `/salud/` (la vista abre una conexión real) | distinto de `ok` → HTTP 503 |
| Tiempo de respuesta | Registros de acceso de gunicorn; prueba de carga mensual | p95 > 1 s |
| Ingesta | Registros en estado *Rechazado* en la última hora | > 3 sin causa conocida |
| Errores de aplicación | Registros del servicio (nivel ERROR) | cualquier error 500 |
| Espacio en la base | Panel del PostgreSQL administrado | > 80 % del plan |
| Integridad | Filas en *Auditoría de operaciones* (admin de Django) | cambios no esperados |

## 2. Endpoint de salud

```bash
curl -s https://dronelog-chile.onrender.com/salud/
# {"estado": "ok", "version": "1.0.0", "base_datos": "ok"}     → HTTP 200
# {"estado": "degradado", "version": "1.0.0", "base_datos": "sin conexión"} → HTTP 503
```

Render usa este mismo endpoint (`healthCheckPath` en `render.yaml`): si responde distinto de 200, no
enruta tráfico a esa instancia y reintenta el despliegue. Un monitor externo gratuito (por ejemplo UptimeRobot)
consulta la misma dirección y avisa por correo.

## 3. Registros (logs)

- **Render:** pestaña *Logs* del servicio `dronelog-chile`; incluye la salida de gunicorn y de Django.
- **Local:** `gunicorn dronelog.wsgi --access-logfile - --error-logfile -`.
- **Base de datos:** pestaña *Metrics* de `dronelog-db` (conexiones, CPU, almacenamiento).

## 4. Auditoría dentro de la base

El disparador `trg_proteger_operacion` registra en `operaciones_auditoriaoperacion` cada cambio a misión,
observaciones o lugar, con el usuario de base de datos y la hora, y bloquea cualquier cambio a los datos
que provienen del registro DJI. Consulta rápida:

```sql
SELECT operacion_id, campo, valor_anterior, valor_nuevo, usuario_bd, cambiado_en
  FROM operaciones_auditoriaoperacion ORDER BY cambiado_en DESC LIMIT 20;
```

## 5. Consultas de operación

```sql
-- Actividad del mes por empresa (vista)
SELECT empresa_id, sum(vuelos) AS vuelos, sum(horas) AS horas
  FROM vw_resumen_operaciones WHERE mes = date_trunc('month', now())::date GROUP BY 1;
-- Totales de una empresa en un rango (función)
SELECT * FROM fn_resumen_empresa(1, '2026-10-01', '2026-12-31');
-- Rechazos de la última hora
SELECT empresa_id, motivo_rechazo, count(*) FROM operaciones_registrovuelo
 WHERE estado = 'rechazado' AND recibido_en > now() - interval '1 hour' GROUP BY 1, 2;
```

## 6. Prueba de carga periódica

Ver `pruebas/carga/locustfile.py`. Línea base medida el 14-12-2026 (gunicorn con 2 procesos y PostgreSQL 16,
50 usuarios concurrentes durante 90 s): 2.040 solicitudes, 0 errores, mediana 14 ms, p95 22 ms, p99 42 ms,
22,7 solicitudes por segundo. Un p95 sobre 1 s indica que hay que agregar instancias (escalamiento horizontal).
