# Procedimientos operativos · DroneLog Chile v0.5.1

Procedimientos para operar la plataforma. Cada uno indica responsable, frecuencia, pasos y evidencia.
Roles: **AP** administrador de plataforma, **AE** administrador de empresa, **PI** piloto, **DEV** equipo de desarrollo.

| Código | Procedimiento | Responsable | Frecuencia |
|---|---|---|---|
| PO-01 | Alta de una empresa cliente | AP | A pedido |
| PO-02 | Alta, cambio de rol y baja de usuarios | AE | A pedido |
| PO-03 | Puesta en marcha del cliente de sincronización | AE / PI | Por equipo nuevo |
| PO-04 | Revisión de registros rechazados | AE | Diaria |
| PO-05 | Liberación de una versión | DEV | Por incremento |
| PO-06 | Respaldo y restauración de la base de datos | AP | Diaria / prueba mensual |
| PO-07 | Rotación de secretos (token, App Key DJI, clave Django) | AP / AE | Semestral o ante exposición |
| PO-08 | Atención de incidentes | AP / DEV | Ante alerta |

## PO-01 Alta de una empresa cliente
1. Ingresar como AP y abrir **Empresas → Nueva empresa**.
2. Registrar nombre y RUT (el sistema valida el dígito verificador y que no se repita).
3. Crear en el mismo formulario al administrador de la empresa y entregarle su contraseña inicial por un canal privado.
4. **Evidencia:** la empresa aparece en el listado con 1 usuario.

## PO-02 Usuarios
1. Ingresar como AE y abrir **Usuarios**.
2. Alta: **Nuevo usuario**, con correo, nombre, contraseña inicial y rol. Cambio: editar y elegir el nuevo rol.
3. Baja: editar y desmarcar **Activo** (nunca eliminar: los registros que envió deben conservar su autor).
4. **Evidencia:** el usuario inactivo no puede ingresar (prueba `test_usuario_inactivo_no_ingresa`).

## PO-03 Cliente de sincronización
1. El piloto (o el AE) abre **Sincronización** y copia la dirección de la API y su token.
2. En el equipo donde DJI Fly guarda los registros, instalar Python 3.12 y ejecutar el comando que muestra la pantalla.
3. Volar o copiar un registro de prueba en la carpeta; en menos de un minuto debe aparecer en **Registros DJI**.
4. **Evidencia:** registro en estado *Procesado* enviado por ese usuario.

## PO-04 Registros rechazados
1. Abrir **Registros DJI** y filtrar visualmente los estados *Rechazado*.
2. Leer el motivo: *duplicado* (no requiere acción), *formato no soportado* o *archivo dañado* (descargar nuevamente desde DJI Fly y reenviar).
3. Si el motivo es *no se pudo descifrar*, avisar al AP para revisar la App Key DJI (PO-07).
4. **Evidencia:** cero rechazos pendientes sin causa conocida.

## PO-05 Liberación de una versión
1. Trabajar en una rama `feature/...` o `claude/...`, nunca directamente en `main`.
2. Abrir un pull request; GitHub Actions ejecuta migraciones, `check` y las pruebas sobre PostgreSQL 16.
3. Con las pruebas en verde y la revisión aprobada, hacer merge a `main` y crear la etiqueta `vX.Y.Z`.
4. Render despliega `main` automáticamente; el contenedor aplica las migraciones al iniciar.
5. Verificar `/salud/`: debe responder 200 con la nueva versión.
6. **Evidencia:** pull request aprobado, ejecución verde de *Pruebas*, etiqueta y nota en `RELEASE_NOTES.md`.

## PO-06 Respaldo y restauración
1. Diario y automático: el PostgreSQL administrado guarda respaldos; además se exporta con
   `pg_dump --format=custom --no-owner "$DATABASE_URL" > dronelog_$(date +%F).dump`.
2. Mensualmente, probar la restauración en una base vacía:
   `pg_restore --no-owner -d "$DATABASE_URL_PRUEBA" dronelog_AAAA-MM-DD.dump` y luego `python manage.py check`.
3. Los archivos originales de los registros se respaldan desde el almacenamiento de objetos.
4. **Evidencia:** archivo de respaldo con fecha y acta de la prueba de restauración.

## PO-07 Rotación de secretos
1. Token de sincronización: el usuario presiona **Generar un token nuevo** y actualiza el cliente.
2. App Key DJI y `DJANGO_SECRET_KEY`: cambiarlas en el panel de variables del servicio y redesplegar.
3. Nunca escribir secretos en el repositorio (`render.yaml` los declara con `sync: false`).
4. **Evidencia:** el token anterior responde 401.

## PO-08 Atención de incidentes
1. La alerta llega por el monitor de `/salud/` (ver `MONITORIZACION.md`) o por un usuario.
2. Clasificar: **S1** plataforma caída, **S2** función crítica (ingesta) fallando, **S3** defecto menor.
3. S1/S2: revisar `/salud/`, los registros del servicio y el estado de la base; si el último despliegue es la causa, volver a la versión anterior (*rollback* desde el panel del proveedor).
4. Registrar el incidente como *issue* en GitHub con causa, solución y prueba que lo cubre.
5. **Evidencia:** issue cerrado con la prueba nueva enlazada.
