"""Objetos que viven dentro de PostgreSQL: vista, función y disparador.

Se crean con la migración 0002 solo cuando el motor es PostgreSQL (en desarrollo con
SQLite la aplicación usa el cálculo equivalente del ORM, ver `consultas.py`).
"""

# Campos que se obtienen del registro DJI: una vez creada la operación no se pueden alterar.
CAMPOS_DEL_REGISTRO = [
    "empresa_id", "registro_id", "inicio", "fin", "duracion_s", "distancia_m", "altura_max_m",
    "velocidad_max_ms", "bateria_inicio_pct", "bateria_fin_pct", "latitud_inicio",
    "longitud_inicio", "modelo_aeronave", "serie_aeronave", "serie_bateria",
]
# Campos que el usuario puede completar: cada cambio queda en la auditoría.
CAMPOS_AUDITADOS = ["mision", "observaciones", "lugar"]

_protegidos = " OR ".join(f"NEW.{c} IS DISTINCT FROM OLD.{c}" for c in CAMPOS_DEL_REGISTRO)
_auditoria = "\n".join(
    f"""    IF NEW.{c} IS DISTINCT FROM OLD.{c} THEN
        INSERT INTO operaciones_auditoriaoperacion
            (operacion_id, campo, valor_anterior, valor_nuevo, usuario_bd, cambiado_en)
        VALUES (OLD.id, '{c}', COALESCE(OLD.{c}, ''), COALESCE(NEW.{c}, ''), current_user, now());
    END IF;"""
    for c in CAMPOS_AUDITADOS)

CREAR = [
    # Vista: resumen mensual por empresa, piloto y aeronave (base de los reportes de Sprint 3).
    """
    CREATE OR REPLACE VIEW vw_resumen_operaciones AS
    SELECT o.empresa_id,
           date_trunc('month', o.inicio AT TIME ZONE 'America/Santiago')::date AS mes,
           o.piloto_id,
           o.aeronave_id,
           count(*)                                         AS vuelos,
           round((sum(o.duracion_s) / 3600.0)::numeric, 2)  AS horas,
           round((sum(o.distancia_m) / 1000.0)::numeric, 2) AS km,
           max(o.altura_max_m)                              AS altura_max_m
      FROM operaciones_operacion o
     GROUP BY 1, 2, 3, 4
    """,
    # Función: totales de una empresa en un rango de fechas (panel de inicio).
    """
    CREATE OR REPLACE FUNCTION fn_resumen_empresa(p_empresa bigint, p_desde date, p_hasta date)
    RETURNS TABLE (vuelos bigint, horas numeric, km numeric, aeronaves bigint, pilotos bigint)
    LANGUAGE sql STABLE AS $$
        SELECT count(*),
               COALESCE(round((sum(duracion_s) / 3600.0)::numeric, 2), 0),
               COALESCE(round((sum(distancia_m) / 1000.0)::numeric, 2), 0),
               count(DISTINCT aeronave_id),
               count(DISTINCT piloto_id)
          FROM operaciones_operacion
         WHERE empresa_id = p_empresa
           AND (inicio AT TIME ZONE 'America/Santiago')::date BETWEEN p_desde AND p_hasta
    $$
    """,
    # Disparador: integridad de los datos del registro y auditoría de los campos editables.
    f"""
    CREATE OR REPLACE FUNCTION fn_proteger_operacion() RETURNS trigger
    LANGUAGE plpgsql AS $$
    BEGIN
        IF {_protegidos} THEN
            RAISE EXCEPTION 'Los datos obtenidos del registro DJI no se pueden modificar (operación %)', OLD.id
                USING ERRCODE = 'integrity_constraint_violation';
        END IF;
{_auditoria}
        RETURN NEW;
    END
    $$
    """,
    "DROP TRIGGER IF EXISTS trg_proteger_operacion ON operaciones_operacion",
    """
    CREATE TRIGGER trg_proteger_operacion
    BEFORE UPDATE ON operaciones_operacion
    FOR EACH ROW EXECUTE FUNCTION fn_proteger_operacion()
    """,
]

ELIMINAR = [
    "DROP TRIGGER IF EXISTS trg_proteger_operacion ON operaciones_operacion",
    "DROP FUNCTION IF EXISTS fn_proteger_operacion()",
    "DROP FUNCTION IF EXISTS fn_resumen_empresa(bigint, date, date)",
    "DROP VIEW IF EXISTS vw_resumen_operaciones",
]


def _ejecutar(sentencias):
    def operacion(apps, schema_editor):
        if schema_editor.connection.vendor != "postgresql":
            return
        for sql in sentencias:
            schema_editor.execute(sql, params=None)
    return operacion


crear = _ejecutar(CREAR)
eliminar = _ejecutar(ELIMINAR)
