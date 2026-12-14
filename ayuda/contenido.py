"""Manual de usuario integrado: el contenido de la ayuda según el rol de quien la consulta.

Cada tema tiene un identificador estable (se usa como ancla `#tema-...` desde los
botones de ayuda contextual de cada pantalla), un título, un resumen y los pasos.
"""
from cuentas.models import Rol

INGRESO = {
    "id": "ingreso",
    "titulo": "Ingresar y salir",
    "resumen": "Se ingresa con el correo y la contraseña que entregó el administrador de su empresa.",
    "pasos": [
        "Abra la dirección de DroneLog Chile en el navegador.",
        "Escriba su correo (no distingue mayúsculas) y su contraseña, y presione «Ingresar».",
        "Para terminar, presione «Salir» en la barra superior. La sesión se cierra en el servidor.",
    ],
}

EMPRESAS = {
    "id": "empresas",
    "titulo": "Dar de alta una empresa cliente",
    "resumen": "Cada empresa es un espacio aislado: sus usuarios solo ven sus propios datos.",
    "pasos": [
        "Entre a «Empresas» y presione «Nueva empresa».",
        "Ingrese el nombre y el RUT (con dígito verificador). El sistema rechaza RUT inválidos o repetidos.",
        "Cree el primer usuario «Administrador de empresa»; desde ahí la empresa se administra sola.",
        "Para suspender a un cliente, desmarque «Activa»: sus usuarios dejan de poder ingresar.",
    ],
}

USUARIOS = {
    "id": "usuarios",
    "titulo": "Crear usuarios y asignar roles",
    "resumen": "Hay cuatro roles: administrador de plataforma, administrador de empresa, piloto y visualizador.",
    "pasos": [
        "Entre a «Usuarios» y presione «Nuevo usuario».",
        "Indique correo, nombre, contraseña inicial y rol. El usuario queda en su empresa automáticamente.",
        "Para quitar el acceso a alguien, edítelo y desmarque «Activo». Sus registros históricos se conservan.",
    ],
}

FLOTA = {
    "id": "flota",
    "titulo": "Registrar pilotos, aeronaves y baterías",
    "resumen": "Con la flota registrada, cada vuelo se asocia solo a su aeronave, batería y piloto.",
    "pasos": [
        "En «Pilotos», registre nombre, RUT, credencial DGAC y su vencimiento; vincule el usuario si el piloto ingresa al sistema.",
        "En «Aeronaves», registre el número de serie tal como lo informa DJI (aparece en el registro de vuelo).",
        "En «Baterías», registre el número de serie y, si corresponde, la aeronave a la que pertenece.",
        "Si llega un vuelo de un equipo no registrado, la operación se crea igual y muestra la serie para registrarla después.",
    ],
}

SINCRONIZACION = {
    "id": "sincronizacion",
    "titulo": "Configurar la sincronización automática",
    "resumen": "El cliente de sincronización envía los registros DJI a la plataforma sin intervención del piloto.",
    "pasos": [
        "Entre a «Sincronización» y genere su token personal. Guárdelo: identifica al usuario ante la API.",
        "Instale el cliente de sincronización en el equipo donde se descargan los registros (vea el manual de instalación).",
        "Configure la carpeta de registros DJI Fly y el token. Desde ese momento el envío es automático.",
        "Si el token se expone, genere uno nuevo: el anterior deja de funcionar de inmediato.",
    ],
}

REGISTROS = {
    "id": "registros",
    "titulo": "Revisar registros y operaciones",
    "resumen": "Cada registro DJI recibido pasa por los estados Recibido → Procesado o Rechazado.",
    "pasos": [
        "Entre a «Registros DJI»: verá cada archivo recibido, quién lo envió y su estado.",
        "Un registro «Procesado» generó una operación: abra el detalle para ver fecha, duración, distancia, altura, batería, trayectoria y eventos.",
        "Un registro «Rechazado» muestra el motivo (archivo dañado, formato no soportado o duplicado). Corrija la causa y vuelva a enviarlo.",
        "Un mismo archivo nunca se registra dos veces: la plataforma lo reconoce por su huella SHA-256.",
    ],
}

OPERACIONES = {
    "id": "operaciones",
    "titulo": "Consultar operaciones y ver el recorrido",
    "resumen": "Cada vuelo recibido se convierte en una operación con sus datos, su recorrido y sus avisos.",
    "pasos": [
        "Entre a «Operaciones»: verá los vuelos de su empresa del más reciente al más antiguo (el piloto ve solo los suyos).",
        "Use los filtros de fecha, piloto y aeronave y presione «Filtrar»; la «X» quita los filtros.",
        "Presione «Ver» para abrir el detalle: horario, duración, altura, velocidad, batería, avisos y el recorrido en el mapa.",
        "El punto verde es el despegue y el rojo el aterrizaje. Bajo el mapa está el perfil de altura y batería.",
        "Los datos del vuelo vienen del registro DJI y no se pueden modificar.",
    ],
}

DATOS_OPERACION = {
    "id": "datos-operacion",
    "titulo": "Agregar misión, lugar y observaciones",
    "resumen": "Son los únicos datos que el archivo DJI no trae; los completa el administrador de empresa.",
    "pasos": [
        "En el detalle de la operación, presione «Misión y observaciones».",
        "Escriba la misión (por ejemplo, «Ronda perimetral nocturna»), el lugar y las observaciones, y presione «Guardar».",
        "Cada cambio queda en el «Historial de cambios» del detalle, con la fecha y el valor anterior.",
    ],
}

PANEL_CONSOLIDADO = {
    "id": "panel-consolidado",
    "titulo": "Usar el panel y descargar reportes",
    "resumen": "El panel consolida vuelos, horas y distancia por período, piloto y aeronave.",
    "pasos": [
        "Entre a «Panel». Sin filtros, muestra toda la actividad de su empresa.",
        "Elija un período (Desde/Hasta) y, si quiere, un piloto o una aeronave, y presione «Filtrar».",
        "«Excel» descarga el listado de esas operaciones, con totales, para entregarlo a un cliente o a la autoridad.",
        "«Bitácora PDF» genera la bitácora del período lista para imprimir o respaldar.",
        "Las descargas respetan siempre los mismos filtros que está viendo en pantalla.",
    ],
}

PANEL = {
    "id": "panel",
    "titulo": "Leer el panel de inicio",
    "resumen": "El inicio resume la actividad de su empresa: registros recibidos y operaciones creadas.",
    "pasos": [
        "Los indicadores se calculan solo con datos de su empresa.",
        "La tabla «Últimos registros» muestra lo más reciente; presione una fila para ver el detalle.",
    ],
}

PREGUNTAS = [
    ("¿Tengo que escribir algo después de volar?",
     "No. El registro de vuelo DJI se envía solo y la operación se crea con los datos del propio registro."),
    ("¿Puedo ver datos de otra empresa?",
     "No. Toda consulta se filtra por la empresa del usuario, tanto en la web como en la API."),
    ("¿Qué hago si un registro quedó rechazado?",
     "Lea el motivo en el detalle. Si el archivo está dañado, vuelva a descargarlo desde la app DJI Fly."),
    ("Soy visualizador, ¿puedo cambiar algo?",
     "No. El visualizador consulta el panel y las operaciones y descarga reportes, pero no modifica datos."),
    ("Olvidé mi contraseña.",
     "Pida al administrador de su empresa que le asigne una nueva desde «Usuarios»."),
]

TEMAS_POR_ROL = {
    Rol.ADMIN_PLATAFORMA: [INGRESO, EMPRESAS, USUARIOS],
    Rol.ADMIN_EMPRESA: [INGRESO, PANEL, PANEL_CONSOLIDADO, OPERACIONES, DATOS_OPERACION, USUARIOS, FLOTA, SINCRONIZACION, REGISTROS],
    Rol.PILOTO: [INGRESO, PANEL, PANEL_CONSOLIDADO, OPERACIONES, SINCRONIZACION, REGISTROS],
    Rol.VISUALIZADOR: [INGRESO, PANEL, PANEL_CONSOLIDADO, OPERACIONES],
}


def temas_para(usuario):
    """Temas del manual que corresponden al rol del usuario (vacío si no tiene rol)."""
    codigo = getattr(getattr(usuario, "rol", None), "codigo", None)
    return TEMAS_POR_ROL.get(codigo, [INGRESO])
