# -*- coding: utf-8 -*-
"""
Analítica Soluciones · Portal (acceso, cliente y administración)
Ejecutar local:  py -m streamlit run app.py

Estructura esperada:
    app.py
    requirements.txt
    .streamlit/secrets.toml
    assets/logoAS.png
"""
from __future__ import annotations

import base64
import calendar
import html as _html
import io
import json
import math
import re
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from supabase import Client, create_client

# ══════════════════════════════════════════════════════════════════════
#  CONFIGURACIÓN  (alineada con el esquema real de Supabase y Google Sheets)
# ══════════════════════════════════════════════════════════════════════
BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "logoAS.png"
DEFAULT_SHEET_ID = "1JJyTC6V59fGsVIvvDWfpfoKCBWfS3blPZElaqiyJ5lg"
CORREO_CONTACTO_DEFAULT = "analiticasoluciones26@gmail.com"

ESTADO_POR_INICIAR = "Por iniciar"
ESTADO_EN_CURSO = "En curso"
ESTADO_TERMINADO = "Terminado"
ESTADOS_FORM = [ESTADO_POR_INICIAR, ESTADO_EN_CURSO, ESTADO_TERMINADO]
ETIQUETA_ESTADO = {
    ESTADO_EN_CURSO: "En curso",
    ESTADO_TERMINADO: "Terminado",
    ESTADO_POR_INICIAR: "Por iniciar",
}

ETAPAS_PROYECTO = [
    (1, "Entrevista"),
    (2, "Informe/bitácora"),
    (3, "Desarrollo"),
    (4, "MVP"),
    (5, "Prueba 15 días"),
    (6, "Ajustes"),
    (7, "Despliegue"),
]

TIPOS_PROYECTO = [
    "Aplicación web",
    "Continuidad",
    "Análisis de datos",
    "Automatización",
    "Consultoría",
    "Otro",
]
PRIORIDADES = ["Baja", "Media", "Alta"]
ESCALA_1_5 = [1, 2, 3, 4, 5]
TIPOS_BLOQUEO = ["Personal", "Vacaciones", "Ocupado"]

HORAS_BASE_POR_TIPO: dict[str, float] = {
    "aplicación web": 24.0,
    "continuidad": 18.0,
    "análisis de datos": 16.0,
    "automatización": 16.0,
    "consultoría": 12.0,
    "otro": 14.0,
}

COMUNAS_POR_REGION: dict[str, list[str]] = {
    "Arica y Parinacota": ["Arica", "Camarones", "General Lagos", "Putre"],
    "Tarapacá": ["Alto Hospicio", "Camiña", "Colchane", "Huara", "Iquique", "Pica", "Pozo Almonte"],
    "Antofagasta": [
        "Antofagasta", "Calama", "María Elena", "Mejillones", "Ollagüe",
        "San Pedro de Atacama", "Sierra Gorda", "Taltal", "Tocopilla",
    ],
    "Atacama": [
        "Alto del Carmen", "Caldera", "Chañaral", "Copiapó", "Diego de Almagro",
        "Freirina", "Huasco", "Tierra Amarilla", "Vallenar",
    ],
    "Coquimbo": [
        "Andacollo", "Canela", "Combarbalá", "Coquimbo", "Illapel", "La Higuera",
        "La Serena", "Los Vilos", "Monte Patria", "Ovalle", "Paihuano",
        "Punitaqui", "Río Hurtado", "Salamanca", "Vicuña",
    ],
    "Valparaíso": [
        "Algarrobo", "Cabildo", "Calera", "Calle Larga", "Cartagena", "Casablanca",
        "Catemu", "Concón", "El Quisco", "El Tabo", "Hijuelas", "Isla de Pascua",
        "Juan Fernández", "La Cruz", "La Ligua", "Limache", "Llaillay", "Los Andes",
        "Nogales", "Olmué", "Panquehue", "Papudo", "Petorca", "Puchuncaví", "Putaendo",
        "Quillota", "Quilpué", "Quintero", "Rinconada", "San Antonio", "San Esteban",
        "San Felipe", "Santa María", "Santo Domingo", "Valparaíso", "Villa Alemana",
        "Viña del Mar", "Zapallar",
    ],
    "Metropolitana de Santiago": [
        "Alhué", "Buin", "Calera de Tango", "Cerrillos", "Cerro Navia", "Colina",
        "Conchalí", "Curacaví", "El Bosque", "El Monte", "Estación Central",
        "Huechuraba", "Independencia", "Isla de Maipo", "La Cisterna", "La Florida",
        "La Granja", "La Pintana", "La Reina", "Lampa", "Las Condes", "Lo Barnechea",
        "Lo Espejo", "Lo Prado", "Macul", "Maipú", "María Pinto", "Melipilla",
        "Ñuñoa", "Padre Hurtado", "Paine", "Pedro Aguirre Cerda", "Peñaflor",
        "Peñalolén", "Pirque", "Providencia", "Pudahuel", "Puente Alto", "Quilicura",
        "Quinta Normal", "Recoleta", "Renca", "San Bernardo", "San Joaquín",
        "San José de Maipo", "San Miguel", "San Pedro", "San Ramón", "Santiago",
        "Talagante", "Tiltil", "Vitacura",
    ],
    "O'Higgins": [
        "Chépica", "Chimbarongo", "Codegua", "Coinco", "Coltauco", "Doñihue",
        "Graneros", "La Estrella", "Las Cabras", "Litueche", "Lolol", "Machalí",
        "Malloa", "Marchihue", "Mostazal", "Nancagua", "Navidad", "Olivar",
        "Palmilla", "Paredones", "Peralillo", "Peumo", "Pichidegua", "Pichilemu",
        "Placilla", "Pumanque", "Quinta de Tilcoco", "Rancagua", "Rengo", "Requínoa",
        "San Fernando", "San Vicente", "Santa Cruz",
    ],
    "Maule": [
        "Cauquenes", "Chanco", "Colbún", "Constitución", "Curepto", "Curicó",
        "Empedrado", "Hualañé", "Licantén", "Linares", "Longaví", "Maule", "Molina",
        "Parral", "Pelarco", "Pelluhue", "Pencahue", "Rauco", "Retiro", "Río Claro",
        "Romeral", "Sagrada Familia", "San Clemente", "San Javier", "San Rafael",
        "Talca", "Teno", "Vichuquén", "Villa Alegre", "Yerbas Buenas",
    ],
    "Ñuble": [
        "Bulnes", "Chillán", "Chillán Viejo", "Cobquecura", "Coelemu", "Coihueco",
        "El Carmen", "Ninhue", "Ñiquén", "Pemuco", "Pinto", "Portezuelo", "Quillón",
        "Quirihue", "Ránquil", "San Carlos", "San Fabián", "San Ignacio",
        "San Nicolás", "Treguaco", "Yungay",
    ],
    "Biobío": [
        "Alto Biobío", "Antuco", "Arauco", "Cabrero", "Cañete", "Chiguayante",
        "Concepción", "Contulmo", "Coronel", "Curanilahue", "Florida", "Hualpén",
        "Hualqui", "Laja", "Lebu", "Los Álamos", "Los Ángeles", "Lota", "Mulchén",
        "Nacimiento", "Negrete", "Penco", "Quilaco", "Quilleco", "San Pedro de la Paz",
        "San Rosendo", "Santa Bárbara", "Santa Juana", "Talcahuano", "Tirúa",
        "Tomé", "Tucapel", "Yumbel",
    ],
    "La Araucanía": [
        "Angol", "Carahue", "Cholchol", "Collipulli", "Cunco", "Curacautín",
        "Curarrehue", "Ercilla", "Freire", "Galvarino", "Gorbea", "Lautaro",
        "Loncoche", "Lonquimay", "Los Sauces", "Lumaco", "Melipeuco",
        "Nueva Imperial", "Padre Las Casas", "Perquenco", "Pitrufquén", "Pucón",
        "Purén", "Renaico", "Saavedra", "Temuco", "Teodoro Schmidt", "Toltén",
        "Traiguén", "Victoria", "Vilcún", "Villarrica",
    ],
    "Los Ríos": [
        "Corral", "Futrono", "La Unión", "Lago Ranco", "Lanco", "Los Lagos",
        "Máfil", "Mariquina", "Paillaco", "Panguipulli", "Río Bueno", "Valdivia",
    ],
    "Los Lagos": [
        "Ancud", "Calbuco", "Castro", "Chaitén", "Chonchi", "Cochamó", "Curaco de Vélez",
        "Dalcahue", "Fresia", "Frutillar", "Futaleufú", "Hualaihué", "Llanquihue",
        "Los Muermos", "Maullín", "Osorno", "Palena", "Puerto Montt", "Puerto Octay",
        "Puerto Varas", "Puqueldón", "Purranque", "Puyehue", "Queilén", "Quellón",
        "Quemchi", "Quinchao", "Río Negro", "San Juan de la Costa", "San Pablo",
    ],
    "Aysén": [
        "Aysén", "Chile Chico", "Cisnes", "Cochrane", "Coyhaique", "Guaitecas",
        "Lago Verde", "O'Higgins", "Río Ibáñez", "Tortel",
    ],
    "Magallanes": [
        "Antártica", "Cabo de Hornos", "Laguna Blanca", "Natales", "Porvenir",
        "Primavera", "Punta Arenas", "Río Verde", "San Gregorio", "Timaukel",
        "Torres del Paine",
    ],
}
REGIONES = list(COMUNAS_POR_REGION.keys())

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre",
]
MESES_CORTO = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS_SEMANA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]

DIAS_MAP_1_7 = {
    "Lun": 1,
    "Mar": 2,
    "Mié": 3,
    "Jue": 4,
    "Vie": 5,
    "Sáb": 6,
    "Dom": 7,
}
NUM_A_DIA = {v: k for k, v in DIAS_MAP_1_7.items()}


def dia_a_weekday(ds: int | None, fecha_ini=None, fecha_fin=None) -> int:
    fi = pd.to_datetime(limpio(fecha_ini), errors="coerce")
    ff = pd.to_datetime(limpio(fecha_fin), errors="coerce")
    if not pd.isna(fi) and not pd.isna(ff) and fi.date() == ff.date():
        return fi.date().weekday()
    if ds is None:
        return 0
    if ds == 0:
        return 0
    if 1 <= ds <= 7:
        return ds - 1
    return ds % 7


def etiqueta_dia_tutoria(ds: int | None, fecha_ini=None, fecha_fin=None) -> str:
    fi = pd.to_datetime(limpio(fecha_ini), errors="coerce")
    ff = pd.to_datetime(limpio(fecha_fin), errors="coerce")
    if not pd.isna(fi) and not pd.isna(ff) and fi.date() == ff.date():
        return DIAS_SEMANA[fi.date().weekday()]
    if ds is None:
        return "—"
    if ds == 0:
        return "Lun"
    if 1 <= ds <= 7:
        return NUM_A_DIA[ds]
    return DIAS_SEMANA[ds % 7]


def dias_presentes_en_rango(fecha_ini: date, fecha_fin: date) -> list[str]:
    if fecha_fin < fecha_ini:
        return []
    presentes: set[int] = set()
    cur = fecha_ini
    tope = min(fecha_fin, fecha_ini + timedelta(days=6))
    while cur <= tope:
        presentes.add(cur.weekday())
        cur += timedelta(days=1)
    return [DIAS_SEMANA[wd] for wd in range(7) if wd in presentes]


NAVY = "#131e3a"
AMARILLO = "#f2d900"
C_EN_CURSO = "#405474"
C_TERMINADO = "#1e896f"
C_POR_INICIAR = "#aebed4"
COLOR_ESTADO = {
    ESTADO_EN_CURSO: C_EN_CURSO,
    ESTADO_TERMINADO: C_TERMINADO,
    ESTADO_POR_INICIAR: C_POR_INICIAR,
}

NAV_ADMIN = [
    ("dashboard", "Inicio", ":material/grid_view:"),
    ("registrar", "Registrar proyecto", ":material/add:"),
    ("planillas", "Cargar planillas", ":material/description:"),
    ("proyectos", "Proyectos", ":material/folder:"),
    ("clientes", "Clientes", ":material/group:"),
    ("tutorias", "Tutorías", ":material/school:"),
    ("personal", "Personal", ":material/schedule:"),
    ("calendario", "Calendario", ":material/calendar_month:"),
    ("informes", "Informes", ":material/bar_chart:"),
]
PAGINAS_ADMIN = {n[0] for n in NAV_ADMIN}
PAGINAS_CLIENTE = {"cliente_inicio", "cliente_perfil"}

COLS = {
    "administrador": ["id_admin", "auth_user_id", "rut", "nombre", "correo", "telefono"],
    "cliente": [
        "id_cliente", "auth_user_id", "rut", "nombre_cliente", "nombre_empresa",
        "correo_cliente", "telefono_cliente", "comuna_cliente", "region_cliente",
    ],
    "proyecto": [
        "id_proyecto", "id_cliente", "id_proyecto_origen", "nombre_proyecto", "objetivo",
        "tipo_proyecto", "prioridad_proyecto", "frecuencia", "impacto", "urgencia",
        "factibilidad", "puntaje_prioridad", "estado_proyecto", "fecha_inicio",
        "fecha_termino_estimada", "fecha_termino_real", "presupuesto",
    ],
    "etapa": ["id_etapa", "nombre_etapa", "orden"],
    "proyecto_etapa": ["id_proyecto_etapa", "id_proyecto", "id_etapa", "fecha_etapa", "created_at"],
    "tutoria": ["id_tutoria", "nombre", "fecha_inicio", "fecha_fin", "created_at"],
    "tutoria_horario": ["id_tutoria_horario", "id_tutoria", "dia_semana", "hora_inicio", "hora_fin"],
    "horario_trabajo": [
        "id_horario", "dia_semana", "hora_inicio", "hora_fin",
        "vigente_desde", "vigente_hasta", "activo", "created_at",
    ],
    "bloqueo_horario": [
        "id_bloqueo", "tipo", "motivo", "fecha_inicio", "fecha_fin",
        "hora_inicio", "hora_fin", "created_at",
    ],
    "mensaje_contacto": [
        "id_mensaje", "id_cliente", "id_proyecto", "asunto", "mensaje", "estado_envio", "created_at",
    ],
    "carga_plantilla": [
        "id_carga", "nombre_archivo", "tipo_plantilla", "estado_carga",
        "filas_total", "filas_error", "detalle_errores", "created_at",
    ],
}

COLUMNAS_CONSOLIDADAS = [
    "tipo_registro",
    "id_registro",
    "rut",
    "nombre",
    "empresa",
    "correo",
    "telefono",
    "region",
    "comuna",
    "objetivo",
    "tipo_proyecto",
    "prioridad_proyecto",
    "frecuencia",
    "urgencia",
    "estado_proyecto",
    "fecha_inicio",
    "fecha_termino_estimada",
    "hora_inicio",
    "hora_fin",
    "presupuesto",
]

PESTANAS_SHEETS = (
    "planilla",
    "Tabla_cliente",
    "clientes",
    "cliente",
    "Tabla_proyecto",
    "proyectos",
    "proyecto",
)

# ══════════════════════════════════════════════════════════════════════
#  PÁGINA + BLOQUEO DE TRADUCCIÓN AUTOMÁTICA DEL NAVEGADOR
# ══════════════════════════════════════════════════════════════════════
try:
    _icono = Image.open(LOGO_PATH)
except Exception:  # noqa: BLE001
    _icono = "📊"

st.set_page_config(
    page_title="Analítica Soluciones",
    page_icon=_icono,
    layout="wide",
    initial_sidebar_state="expanded",
)

ss = st.session_state
ss.setdefault("pantalla", "inicio")
ss.setdefault("rol", None)
ss.setdefault("usuario", None)
ss.setdefault("admin_menu_movil_abierto", False)


def desactivar_traduccion_navegador():
    components.html(
        """
        <script>
        (function() {
            function setAttrIfDiff(el, attr, val) {
                if (el && el.getAttribute(attr) !== val) {
                    el.setAttribute(attr, val);
                }
            }
            function addClassIfMissing(el, cls) {
                if (el && el.classList && !el.classList.contains(cls)) {
                    el.classList.add(cls);
                }
            }
            function aplicarSinTraducir(doc) {
                if (!doc) return;
                try {
                    setAttrIfDiff(doc.documentElement, 'lang', 'es');
                    setAttrIfDiff(doc.documentElement, 'xml:lang', 'es');
                    setAttrIfDiff(doc.documentElement, 'translate', 'no');
                    addClassIfMissing(doc.documentElement, 'notranslate');
                    if (doc.body) {
                        setAttrIfDiff(doc.body, 'lang', 'es');
                        setAttrIfDiff(doc.body, 'translate', 'no');
                        addClassIfMissing(doc.body, 'notranslate');
                    }
                    if (doc.head) {
                        var metaG = doc.head.querySelector('meta[name="google"]');
                        if (!metaG) {
                            metaG = doc.createElement('meta');
                            metaG.setAttribute('name', 'google');
                            metaG.setAttribute('content', 'notranslate');
                            doc.head.appendChild(metaG);
                        } else {
                            setAttrIfDiff(metaG, 'content', 'notranslate');
                        }
                        var metaL = doc.head.querySelector('meta[http-equiv="Content-Language"]');
                        if (!metaL) {
                            metaL = doc.createElement('meta');
                            metaL.setAttribute('http-equiv', 'Content-Language');
                            metaL.setAttribute('content', 'es');
                            doc.head.appendChild(metaL);
                        } else {
                            setAttrIfDiff(metaL, 'content', 'es');
                        }
                    }
                    var conts = doc.querySelectorAll('.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"]');
                    for (var i = 0; i < conts.length; i++) {
                        setAttrIfDiff(conts[i], 'lang', 'es');
                        setAttrIfDiff(conts[i], 'translate', 'no');
                        addClassIfMissing(conts[i], 'notranslate');
                    }
                } catch (e) {}
            }
            aplicarSinTraducir(document);
            try {
                var pWin = window.parent;
                var pDoc = pWin.document;
                aplicarSinTraducir(pDoc);
                if (!pWin.__asNoTranslateHtmlObserver && pDoc.documentElement) {
                    var obsHtml = new MutationObserver(function() {
                        aplicarSinTraducir(pDoc);
                    });
                    obsHtml.observe(pDoc.documentElement, {
                        attributes: true,
                        attributeFilter: ['translate', 'lang', 'xml:lang', 'class'],
                    });
                    pWin.__asNoTranslateHtmlObserver = obsHtml;
                }
                if (!pWin.__asNoTranslateObserver && pDoc.body) {
                    var obsBody = new MutationObserver(function() {
                        aplicarSinTraducir(pDoc);
                    });
                    obsBody.observe(pDoc.body, {
                        attributes: true,
                        attributeFilter: ['translate', 'lang', 'class'],
                        childList: true,
                        subtree: true,
                    });
                    pWin.__asNoTranslateObserver = obsBody;
                }
            } catch (e) {}
        })();
        </script>
        """,
        height=0,
        width=0,
    )


# ══════════════════════════════════════════════════════════════════════
#  UTILIDADES
# ══════════════════════════════════════════════════════════════════════
ICONOS = {
    "user": '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
    "shield": (
        '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1'
        'c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
    "alert": (
        '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/>'
        '<path d="M12 9v4"/><path d="M12 17h.01"/>'
    ),
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    "lock": '<circle cx="12" cy="16" r="1"/><rect x="3" y="10" width="18" height="12" rx="2"/><path d="M7 10V7a5 5 0 0 1 10 0v3"/>',
    "check": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "spark": (
        '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 '
        '9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 '
        '.964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>'
    ),
}


def svg(nombre: str, size: int = 18, color: str = "currentColor") -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'style="flex:none">{ICONOS[nombre]}</svg>'
    )


def md(s: str):
    limpio_txt = " ".join(l.strip() for l in s.strip().splitlines() if l.strip())
    st.markdown(limpio_txt.replace("$", "&#36;"), unsafe_allow_html=True)


def esc(x) -> str:
    return _html.escape(str(x)) if x is not None else ""


def limpio(x):
    try:
        if x is None or pd.isna(x):
            return None
    except (TypeError, ValueError):
        pass
    return x


def _a_texto(valor) -> str:
    v = limpio(valor)
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def clp(n) -> str:
    n = limpio(n)
    if n is None:
        return "$0"
    return "$" + f"{float(n):,.0f}".replace(",", ".")


def pct(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def fecha_txt(x) -> str:
    x = limpio(x)
    if x is None:
        return "—"
    d = pd.to_datetime(x, errors="coerce")
    return "—" if pd.isna(d) else d.strftime("%d/%m/%Y")


def fecha_corta_txt(x) -> str:
    x = limpio(x)
    if x is None:
        return "—"
    d = pd.to_datetime(x, errors="coerce")
    if pd.isna(d):
        return "—"
    return f"{d.day} {MESES_CORTO[d.month - 1]} {d.year}"


def hora_txt(x) -> str:
    x = limpio(x)
    return "" if x is None else str(x)[:5]


def formato_rango_horario(h_ini: str | None, h_fin: str | None, fallback_todo_dia: bool = False) -> str:
    hi = (h_ini or "").strip()
    hf = (h_fin or "").strip()
    if hi and hf:
        return f"{hi} – {hf}"
    if hi:
        return hi
    return "Todo el día" if fallback_todo_dia else ""


def formato_rango_bloqueo(h_ini: str | None, h_fin: str | None) -> str:
    hi = (h_ini or "").strip()
    hf = (h_fin or "").strip()
    if (not hi and not hf) or (hi.startswith("00:00") and (not hf or hf.startswith("00:00"))):
        return "Todo el día"
    return formato_rango_horario(hi, hf, fallback_todo_dia=True)


def entero(x):
    x = limpio(x)
    if x is None:
        return None
    s = str(x).strip()
    if s == "":
        return None
    try:
        return int(float(s.replace(",", ".")))
    except (TypeError, ValueError):
        return None


def render_logo_centrado(width: int = 112):
    try:
        if LOGO_PATH and Path(LOGO_PATH).exists():
            b64 = base64.b64encode(Path(LOGO_PATH).read_bytes()).decode("utf-8")
            st.markdown(
                f"""
                <div style="display: flex; justify-content: center; align-items: center; width: 100%; margin: 0.25rem 0 0.75rem 0;">
                    <img src="data:image/png;base64,{b64}" width="{width}" style="display: block; margin: 0 auto; border-radius: 50%;" alt="Analítica Soluciones" />
                </div>
                """,
                unsafe_allow_html=True,
            )
    except Exception:  # noqa: BLE001
        pass


def norm_rut(s: str | None) -> str:
    raw = re.sub(r"[^0-9kK]", "", _a_texto(s).upper())
    if len(raw) < 2:
        return _a_texto(s)
    cuerpo, dv = raw[:-1], raw[-1]
    cuerpo_fmt = f"{int(cuerpo):,}".replace(",", ".")
    return f"{cuerpo_fmt}-{dv}"


def limpia_rut_admin(s: str | None) -> str:
    return re.sub(r"[^0-9kK]", "", _a_texto(s).upper())


def _calcular_dv_rut(cuerpo_num: str) -> str:
    suma = 0
    factor = 2
    for dig in reversed(cuerpo_num):
        suma += int(dig) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def parsear_rut_chileno(rut_raw: str | None) -> str | None:
    raw = _a_texto(rut_raw).upper()
    if not raw or re.search(r"[^0-9K.\-\s]", raw):
        return None
    limpio_rut = re.sub(r"[^0-9K]", "", raw)
    if len(limpio_rut) < 8 or len(limpio_rut) > 9:
        return None
    cuerpo, dv = limpio_rut[:-1], limpio_rut[-1]
    if not cuerpo.isdigit() or not re.fullmatch(r"[0-9K]", dv):
        return None
    cuerpo_int = int(cuerpo)
    if cuerpo_int < 1_000_000 or cuerpo_int > 99_999_999:
        return None
    if _calcular_dv_rut(str(cuerpo_int)) != dv:
        return None
    cuerpo_fmt = f"{cuerpo_int:,}".replace(",", ".")
    return f"{cuerpo_fmt}-{dv}"


def formato_rut_con_puntos_y_guion(s: str | None) -> str | None:
    txt = _a_texto(s).upper()
    if not re.fullmatch(r"\d{1,2}\.\d{3}\.\d{3}-[0-9K]", txt):
        return None
    cuerpo, dv = txt.split("-", 1)
    cuerpo_num = cuerpo.replace(".", "")
    cuerpo_int = int(cuerpo_num)
    if cuerpo_int < 1_000_000 or cuerpo_int > 99_999_999:
        return None
    if _calcular_dv_rut(str(cuerpo_int)) != dv:
        return None
    cuerpo_fmt = f"{cuerpo_int:,}".replace(",", ".")
    return f"{cuerpo_fmt}-{dv}"


def limpia_rut_cmp(s) -> str:
    txt = _a_texto(s).upper()
    if not txt or txt in ("NAN", "NONE", "<NA>"):
        return ""
    if "-" in txt:
        cuerpo_parte, dv_parte = txt.split("-", 1)
        cuerpo_num = re.sub(r"\D", "", cuerpo_parte)
        dv_num = re.sub(r"[^0-9K]", "", dv_parte)[:1]
        return f"{cuerpo_num}{dv_num}"
    return re.sub(r"[^0-9K]", "", txt)


def _clave_sync(r: dict) -> str:
    tipo_s = _a_texto(r.get("tipo_registro")).lower()
    rut_s = limpia_rut_cmp(r.get("rut"))
    nom_s = _a_texto(r.get("nombre")).lower()
    return f"{tipo_s}|{rut_s}|{nom_s}"


def norm_estado(v) -> str:
    s = _a_texto(v).lower()
    if s in ("terminado", "terminada", "finalizado", "completado", "entregado", "desplegado", "desplegada"):
        return ESTADO_TERMINADO
    if s in ("activo", "activa", "en curso", "iniciado"):
        return ESTADO_EN_CURSO
    return ESTADO_POR_INICIAR


def es_tipo(valor, prefijo: str) -> bool:
    return _a_texto(valor).lower().startswith(prefijo)


@st.cache_resource(show_spinner=False)
def logo_b64() -> str:
    try:
        return base64.b64encode(LOGO_PATH.read_bytes()).decode()
    except Exception:  # noqa: BLE001
        return ""


def logo_html(size: int = 72) -> str:
    b = logo_b64()
    if not b:
        return ""
    return f'<img src="data:image/png;base64,{b}" width="{size}" height="{size}" style="border-radius:50%;display:block"/>'


def ir(pantalla: str):
    ss["pantalla"] = pantalla
    ss["admin_menu_movil_abierto"] = False
    for k in (
        "errores", "resultado", "resultado_cli", "resultado_pf",
        "planilla_estado", "resultado_msg", "login_error",
        "li_correo_admin", "li_clave_admin", "li_correo_cliente",
    ):
        ss.pop(k, None)


def poner(clave: str, valor):
    ss[clave] = valor


# ══════════════════════════════════════════════════════════════════════
#  SUPABASE
# ══════════════════════════════════════════════════════════════════════
def sb() -> Client:
    if "_sb" not in ss:
        ss["_sb"] = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    return ss["_sb"]


def invalidar():
    ss["_cache"] = {}
    ss["_errores_db"] = {}


def consulta(nombre: str, col: str | None = None, vals=None) -> pd.DataFrame:
    vals_t = tuple(int(v) for v in vals if entero(v) is not None) if vals is not None else None
    clave = (nombre, col, vals_t)
    cache = ss.setdefault("_cache", {})
    if clave in cache:
        return cache[clave]
    vacio = pd.DataFrame(columns=COLS[nombre])
    if col is not None and not vals_t:
        cache[clave] = vacio
        return vacio
    try:
        q = sb().table(nombre).select("*")
        if col is not None:
            q = q.in_(col, list(vals_t))
        datos = q.execute().data or []
        df = pd.DataFrame(datos).reindex(columns=COLS[nombre]) if datos else vacio
    except Exception as e:  # noqa: BLE001
        ss.setdefault("_errores_db", {})[nombre] = str(e)
        df = vacio
    cache[clave] = df
    return df


def avisos_db():
    for tabla, err in ss.get("_errores_db", {}).items():
        st.warning(
            f"No se pudo leer la tabla «{tabla}». Revisa que esté expuesta en Data API "
            f"y que las políticas (RLS) de Supabase permitan leerla. Detalle: {err}"
        )


def mapa_etapas() -> tuple[dict[int, tuple[str, int]], dict[str, int]]:
    df_e = consulta("etapa")
    por_id: dict[int, tuple[str, int]] = {}
    por_nom: dict[str, int] = {}
    for r in df_e.to_dict("records"):
        ide = entero(r.get("id_etapa"))
        nom = limpio(r.get("nombre_etapa"))
        ord_i = entero(r.get("orden")) or 1
        if ide is not None and nom:
            por_id[ide] = (nom, ord_i)
            por_nom[nom.strip().lower()] = ide
    if not por_id:
        for ord_i, nom in ETAPAS_PROYECTO:
            por_id[ord_i] = (nom, ord_i)
            por_nom[nom.strip().lower()] = ord_i
    return por_id, por_nom


# ══════════════════════════════════════════════════════════════════════
#  GOOGLE SHEETS (lectura y escritura segura por pestaña)
# ══════════════════════════════════════════════════════════════════════
def obtener_sheet_id() -> str:
    return str(st.secrets.get("SHEET_CLIENTES_ID", DEFAULT_SHEET_ID)).strip() or DEFAULT_SHEET_ID


def leer_pestana_sheets(pestana: str) -> pd.DataFrame:
    sheet_id = obtener_sheet_id()
    pestana_enc = urllib.parse.quote(pestana.strip())
    url_sheet = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={pestana_enc}"
    df = pd.read_csv(url_sheet, dtype=str)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.replace(r"^\s*$", pd.NA, regex=True).dropna(how="all").fillna("")
    return df


def anexar_fila_google_sheets(pestana: str, fila: dict) -> tuple[bool, str]:
    webhook_url = str(st.secrets.get("GOOGLE_APPS_SCRIPT_WEBHOOK_URL", "")).strip()
    sheet_id = obtener_sheet_id()

    if webhook_url:
        try:
            payload_bytes = json.dumps({
                "accion": "anexar_fila",
                "sheet_id": sheet_id,
                "pestana": pestana,
                "fila": fila,
            }).encode("utf-8")
            req = urllib.request.Request(
                webhook_url,
                data=payload_bytes,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                body = resp.read().decode("utf-8", errors="ignore")
            return True, f"Sincronizado con la planilla en la pestaña «{pestana}»." + (f" ({body.strip()})" if body.strip() else "")
        except Exception as e:  # noqa: BLE001
            return False, f"No se pudo escribir en Google Sheets ({pestana}): {e}"

    sa_raw = st.secrets.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if sa_raw:
        try:
            import gspread
            from google.oauth2.service_account import Credentials

            sa_info = json.loads(sa_raw) if isinstance(sa_raw, str) else dict(sa_raw)
            scopes = ["https://www.googleapis.com/auth/spreadsheets"]
            creds = Credentials.from_service_account_info(sa_info, scopes=scopes)
            gc = gspread.authorize(creds)
            ws = gc.open_by_key(sheet_id).worksheet(pestana)
            headers = ws.row_values(1)
            if not headers:
                headers = list(fila.keys())
                ws.append_row(headers)
            row_vals = [_a_texto(fila.get(h, "")) for h in headers]
            ws.append_row(row_vals)
            return True, f"Sincronizado con la planilla en la pestaña «{pestana}»."
        except Exception as e:  # noqa: BLE001
            return False, f"No se pudo escribir en Google Sheets ({pestana}): {e}"

    return False, ""


def _sheets_escritura_configurada() -> bool:
    webhook_url = str(st.secrets.get("GOOGLE_APPS_SCRIPT_WEBHOOK_URL", "")).strip()
    sa_raw = st.secrets.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    return bool(webhook_url or sa_raw)


def guardar_en_planilla_automatico(pestana: str, fila: dict) -> tuple[bool, str]:
    if not _sheets_escritura_configurada():
        return False, ""
    ok, msg = anexar_fila_google_sheets(pestana, fila)
    registrar_carga_log(
        nombre_archivo=f"auto_{pestana}.gsheet",
        tipo_plantilla=pestana,
        estado_carga="completada" if ok else "pendiente",
        filas_total=1,
        errores=[] if ok else ([str(msg)] if msg else []),
    )
    return ok, str(msg)


# ══════════════════════════════════════════════════════════════════════
#  AGENDA · bloques coherentes en todo el plazo + liberación al desplegar
# ══════════════════════════════════════════════════════════════════════
DURACION_SESION_MIN = 120
DESCANSO_BLOQUES_MIN = 20
SESIONES_MAX_SEMANA = 5
PASO_MIN = 30
ESTADOS_SESION_OCUPAN = ("programada", "realizada")


def hoy_agenda() -> date:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Santiago")).date()
    except Exception:  # noqa: BLE001
        return date.today()


def codigo_proyecto(idp) -> str:
    idp_i = entero(idp)
    return f"PRJ-{idp_i:03d}" if idp_i is not None else "PRJ"


def _fecha_ag(v):
    v = limpio(v)
    if v is None:
        return None
    d = pd.to_datetime(v, errors="coerce")
    return None if pd.isna(d) else d.date()


def _min_ag(v):
    v = limpio(v)
    if v is None:
        return None
    if isinstance(v, time):
        return v.hour * 60 + v.minute
    try:
        h, m = str(v)[:5].split(":")
        return int(h) * 60 + int(m)
    except ValueError:
        return None


def _rango_bloqueo_minutos(hora_ini, hora_fin) -> tuple[int, int]:
    a = _min_ag(hora_ini)
    z = _min_ag(hora_fin)
    if a is None and z is None:
        return 0, 1440
    if a == 0 and (z == 0 or z is None):
        return 0, 1440
    if a is None:
        a = 0
    if z is None or (z == 0 and a > 0):
        z = 1440
    if z <= a:
        return 0, 1440
    return max(0, a), min(1440, z)


def _hora_sql(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}:00"


def calcular_puntaje_prioridad_proyecto(p: dict, fecha_ref: date | None = None) -> float:
    hoy = fecha_ref or hoy_agenda()
    prio_map = {"baja": 1, "media": 2, "alta": 3}
    prio_val = prio_map.get(_a_texto(p.get("prioridad_proyecto")).lower(), 2)
    urg_val = min(max(entero(p.get("urgencia")) or 3, 1), 5)
    freq_val = min(max(entero(p.get("frecuencia")) or 3, 1), 5)
    imp_val = min(max(entero(p.get("impacto")) or 3, 1), 5)

    f_fin = _fecha_ag(p.get("fecha_termino_estimada"))
    bono_plazo = 0.0
    if f_fin is not None:
        dias_restantes = max(0, (f_fin - hoy).days)
        if dias_restantes <= 7:
            bono_plazo = 12.0
        elif dias_restantes <= 14:
            bono_plazo = 8.0
        elif dias_restantes <= 30:
            bono_plazo = 4.0
        else:
            bono_plazo = 1.5 / (1.0 + dias_restantes / 30.0)

    return round((prio_val * 10.0) + (urg_val * 3.0) + (freq_val * 1.5) + imp_val + bono_plazo, 2)


def peso_prioridad_urgencia(p: dict) -> int:
    return int(round(calcular_puntaje_prioridad_proyecto(p)))


def estimar_horas_requeridas_proyecto(p: dict, hoy: date | None = None) -> float:
    tipo_txt = (_a_texto(p.get("tipo_proyecto")) or "otro").lower()
    base = HORAS_BASE_POR_TIPO.get(tipo_txt, 14.0)

    prio_map = {"baja": 1, "media": 2, "alta": 3}
    prio_val = prio_map.get(_a_texto(p.get("prioridad_proyecto")).lower(), 2)
    urg_val = min(max(entero(p.get("urgencia")) or 3, 1), 5)
    freq_val = min(max(entero(p.get("frecuencia")) or 3, 1), 5)
    imp_val = min(max(entero(p.get("impacto")) or 3, 1), 5)

    factor = 0.72 + (prio_val * 0.10) + (urg_val * 0.05) + (imp_val * 0.04) + (freq_val * 0.03)
    horas_base_ajustadas = base * factor

    ref_hoy = hoy or hoy_agenda()
    inicio = max(_fecha_ag(p.get("fecha_inicio")) or ref_hoy, ref_hoy)
    fin = _fecha_ag(p.get("fecha_termino_estimada"))
    if fin is not None and fin >= inicio:
        semanas_totales = max(1.0, ((fin - inicio).days + 1) / 7.0)
        ritmo_semanal_h = max(1.5, min(6.0, 1.5 + (freq_val * 0.45) + (prio_val * 0.5) + (0.4 if urg_val >= 4 else 0.0)))
        horas_por_duracion = semanas_totales * ritmo_semanal_h
        horas_estimadas = max(horas_base_ajustadas, min(horas_por_duracion, horas_base_ajustadas + semanas_totales * 1.4))
    else:
        horas_estimadas = horas_base_ajustadas

    return round(max(4.0, min(160.0, horas_estimadas)), 1)


def duracion_bloque_minutos_proyecto(p: dict, minutos_restantes: int) -> int:
    if minutos_restantes <= 0:
        return 0
    prio_str = (_a_texto(p.get("prioridad_proyecto")) or "Media").lower()
    urg_val = min(max(entero(p.get("urgencia")) or 3, 1), 5)

    if prio_str == "alta" or urg_val >= 4:
        ideal = 150
    elif prio_str == "media" or urg_val == 3:
        ideal = 120
    else:
        ideal = 90

    if minutos_restantes <= ideal:
        return max(60, ((minutos_restantes + PASO_MIN - 1) // PASO_MIN) * PASO_MIN)
    return ideal


def sesiones_semanales_proyecto(p: dict, hoy: date | None = None) -> int:
    base_freq = min(max(entero(p.get("frecuencia")) or 2, 1), 3)
    prio_str = (_a_texto(p.get("prioridad_proyecto")) or "Media").lower()
    urg_val = min(max(entero(p.get("urgencia")) or 3, 1), 5)

    bonus_prio = {"baja": 0, "media": 0, "alta": 1}.get(prio_str, 0)
    bonus_urg = 1 if urg_val >= 4 else 0
    sesiones_sem = max(1, min(4, base_freq + bonus_prio + bonus_urg))

    ref_hoy = hoy or hoy_agenda()
    inicio = max(_fecha_ag(p.get("fecha_inicio")) or ref_hoy, ref_hoy)
    fin = _fecha_ag(p.get("fecha_termino_estimada"))
    if fin is not None and fin >= inicio:
        semanas_disp = max(1.0, ((fin - inicio).days + 1) / 7.0)
        horas_totales = estimar_horas_requeridas_proyecto(p, ref_hoy)
        dur_min = duracion_bloque_minutos_proyecto(p, int(round(horas_totales * 60)))
        bloques_necesarios = max(1, int(math.ceil((horas_totales * 60.0) / max(60, dur_min))))
        sesiones_por_plazo = max(1, int(math.ceil(bloques_necesarios / semanas_disp)))
        sesiones_sem = max(1, min(SESIONES_MAX_SEMANA, max(sesiones_sem, sesiones_por_plazo)))

    return sesiones_sem


def _leer(tabla: str, col: str | None = None, vals=None, col_fecha: str | None = None,
          desde: date | None = None, hasta: date | None = None, orden: str | None = None) -> list[dict]:
    filas, i = [], 0
    while True:
        q = sb().table(tabla).select("*")
        if col is not None:
            q = q.in_(col, list(vals))
        if col_fecha is not None:
            if desde is not None:
                q = q.gte(col_fecha, desde.isoformat())
            if hasta is not None:
                q = q.lte(col_fecha, hasta.isoformat())
        if orden is not None:
            q = q.order(orden)
        lote = q.range(i, i + 999).execute().data or []
        filas += lote
        if len(lote) < 1000:
            return filas
        i += 1000


def tramos_trabajo(dia: date, horarios: list[dict]) -> list[tuple[int, int]]:
    out = []
    for h in horarios:
        if h.get("activo") is False:
            continue
        if entero(h.get("dia_semana")) != dia.isoweekday():
            continue
        vd, vh = _fecha_ag(h.get("vigente_desde")), _fecha_ag(h.get("vigente_hasta"))
        if (vd and dia < vd) or (vh and dia > vh):
            continue
        a, z = _min_ag(h.get("hora_inicio")), _min_ag(h.get("hora_fin"))
        if a is not None and z is not None and z > a:
            out.append((a, z))
    return sorted(out)


def ocupacion(desde: date, hasta: date, bloqueos, tutorias, tut_horarios, sesiones) -> dict:
    ocu: dict[date, list[tuple[int, int]]] = {}

    def marcar(d, a, z):
        ocu.setdefault(d, []).append((a, z))

    def dias(ini, fin):
        d, tope = max(ini, desde), min(fin, hasta)
        while d <= tope:
            yield d
            d += timedelta(days=1)

    for b in bloqueos:
        bi = _fecha_ag(b.get("fecha_inicio"))
        if bi is None:
            continue
        bf = _fecha_ag(b.get("fecha_fin")) or bi
        a, z = _rango_bloqueo_minutos(b.get("hora_inicio"), b.get("hora_fin"))
        for d in dias(bi, bf):
            marcar(d, a, z)

    rango = {}
    for t in tutorias:
        idt, ti, tf = entero(t.get("id_tutoria")), _fecha_ag(t.get("fecha_inicio")), _fecha_ag(t.get("fecha_fin"))
        if idt is not None and ti and tf:
            rango[idt] = (ti, tf)
    for h in tut_horarios:
        idt = entero(h.get("id_tutoria"))
        ds, a, z = entero(h.get("dia_semana")), _min_ag(h.get("hora_inicio")), _min_ag(h.get("hora_fin"))
        if idt not in rango or ds is None or a is None or z is None:
            continue
        t_ini, t_fin = rango[idt]
        wd = dia_a_weekday(ds, t_ini, t_fin)
        for d in dias(t_ini, t_fin):
            if d.weekday() == wd:
                marcar(d, a, z)

    for s in sesiones:
        if (_a_texto(s.get("estado_sesion")) or "programada") not in ESTADOS_SESION_OCUPAN:
            continue
        d, a, z = _fecha_ag(s.get("fecha_sesion")), _min_ag(s.get("hora_inicio")), _min_ag(s.get("hora_fin"))
        if d and desde <= d <= hasta and a is not None and z is not None:
            marcar(d, max(0, a - DESCANSO_BLOQUES_MIN), min(1440, z + DESCANSO_BLOQUES_MIN))
    return ocu


def hueco_libre(dia: date, dur: int, horarios: list[dict], ocu: dict):
    ocupados = ocu.get(dia, [])
    for a, z in tramos_trabajo(dia, horarios):
        m = a
        while m + dur <= z:
            choques = [y for x, y in ocupados if m < y and m + dur > x]
            if not choques:
                return m, m + dur
            prox = min(choques)
            m = max(m + 1, prox)
    return None


def repartir_proyecto(p: dict, horarios: list[dict], ocu: dict, hoy: date, dur: int = DURACION_SESION_MIN):
    inicio = max(_fecha_ag(p.get("fecha_inicio")) or hoy, hoy)
    fin = _fecha_ag(p.get("fecha_termino_estimada"))
    if fin is None or fin < inicio:
        return [], 0

    horas_objetivo = estimar_horas_requeridas_proyecto(p, hoy)
    minutos_objetivo = int(round(horas_objetivo * 60))
    idp = entero(p.get("id_proyecto"))

    total_dias = (fin - inicio).days + 1
    total_semanas = max(1, int(math.ceil(total_dias / 7.0)))
    freq_max_sem = sesiones_semanales_proyecto(p, hoy)
    bloques_deseados = max(1, int(math.ceil(minutos_objetivo / max(60, dur))))
    bloques_tope_plazo = total_semanas * freq_max_sem
    bloques_objetivo = min(bloques_deseados, bloques_tope_plazo)

    cuota_base_sem = max(1, bloques_objetivo // total_semanas)
    resto_bloques = bloques_objetivo - (cuota_base_sem * total_semanas)

    nuevas = []
    minutos_asignados = 0
    semana_idx = 0
    semana_inicio = inicio

    while semana_inicio <= fin and len(nuevas) < bloques_objetivo and minutos_asignados < minutos_objetivo:
        n_dias = min(7, (fin - semana_inicio).days + 1)
        cuota_sem = cuota_base_sem + (1 if semana_idx < resto_bloques else 0)
        cuota_sem = min(cuota_sem, freq_max_sem, bloques_objetivo - len(nuevas))

        usados: set[date] = set()
        for k in range(cuota_sem):
            if minutos_asignados >= minutos_objetivo or len(nuevas) >= bloques_objetivo:
                break
            dur_bloque = duracion_bloque_minutos_proyecto(p, minutos_objetivo - minutos_asignados)
            arranque = (k * n_dias) // max(1, cuota_sem)
            for j in range(n_dias):
                dia = semana_inicio + timedelta(days=(arranque + j) % n_dias)
                if dia in usados:
                    continue
                hueco = hueco_libre(dia, dur_bloque, horarios, ocu) or hueco_libre(dia, min(dur_bloque, 60), horarios, ocu)
                if hueco:
                    ocu.setdefault(dia, []).append((
                        max(0, hueco[0] - DESCANSO_BLOQUES_MIN),
                        min(1440, hueco[1] + DESCANSO_BLOQUES_MIN),
                    ))
                    usados.add(dia)
                    minutos_asignados += (hueco[1] - hueco[0])
                    nuevas.append({
                        "id_proyecto": idp,
                        "fecha_sesion": dia.isoformat(),
                        "hora_inicio": _hora_sql(hueco[0]),
                        "hora_fin": _hora_sql(hueco[1]),
                        "estado_sesion": "programada",
                    })
                    break

        semana_inicio += timedelta(days=7)
        semana_idx += 1

    return nuevas, bloques_objetivo


def limpiar_sesiones_proyecto_finalizado(id_proyecto: int):
    try:
        sb().table("sesion_programada").delete() \
            .eq("id_proyecto", int(id_proyecto)) \
            .eq("estado_sesion", "programada").execute()
        invalidar()
    except Exception:  # noqa: BLE001
        pass


def agendar_proyectos(ids: list[int]):
    try:
        hoy = hoy_agenda()
        ids = [int(i) for i in ids if entero(i) is not None]
        if not ids:
            return None
        agendables, sin_fecha = [], []
        for p in _leer("proyecto", "id_proyecto", ids):
            raw = _a_texto(p.get("estado_proyecto")).lower()
            idp_actual = entero(p.get("id_proyecto"))
            if raw == "cancelado" or norm_estado(raw) == ESTADO_TERMINADO:
                if idp_actual is not None:
                    limpiar_sesiones_proyecto_finalizado(idp_actual)
                continue
            (agendables if _fecha_ag(p.get("fecha_termino_estimada")) else sin_fecha).append(p)
        if not agendables:
            if sin_fecha:
                return ("aviso", "Agrega una fecha de entrega para agendar automáticamente sus bloques en el calendario.")
            return None

        horarios = _leer("horario_trabajo")
        if not [h for h in horarios if h.get("activo") is not False]:
            return ("aviso", "Configura tu horario laboral en la sección Personal para agendar los bloques automáticamente.")

        ids_agendables = [entero(p.get("id_proyecto")) for p in agendables if entero(p.get("id_proyecto")) is not None]
        if ids_agendables:
            sb().table("sesion_programada").delete().in_("id_proyecto", ids_agendables) \
                .gte("fecha_sesion", hoy.isoformat()).eq("estado_sesion", "programada").execute()

        agendables.sort(key=lambda p: (
            -calcular_puntaje_prioridad_proyecto(p, hoy),
            -(entero(p.get("puntaje_prioridad")) or 0),
            _fecha_ag(p.get("fecha_termino_estimada")),
        ))
        hasta = max(_fecha_ag(p.get("fecha_termino_estimada")) for p in agendables)
        ocu = ocupacion(
            hoy, hasta,
            _leer("bloqueo_horario"), _leer("tutoria"), _leer("tutoria_horario"),
            _leer("sesion_programada", col_fecha="fecha_sesion", desde=hoy, hasta=hasta, orden="id_sesion"),
        )

        filas, esperadas = [], 0
        for p in agendables:
            dur_proy = duracion_bloque_minutos_proyecto(p, int(round(estimar_horas_requeridas_proyecto(p, hoy) * 60)))
            nuevas, esp = repartir_proyecto(p, horarios, ocu, hoy, dur=dur_proy)
            filas += nuevas
            esperadas += esp
        for i in range(0, len(filas), 200):
            sb().table("sesion_programada").insert(filas[i:i + 200]).execute()
        invalidar()

        if esperadas == 0:
            return ("aviso", "La fecha de entrega ya pasó, por lo que no se agendaron bloques nuevos.")
        faltan = esperadas - len(filas)
        if faltan == 0 and not sin_fecha:
            return ("ok", f"Se agendaron {len(filas)} sesiones de trabajo distribuidas en el plazo del proyecto.")
        return (
            "aviso",
            f"Se agendaron {len(filas)} sesiones de trabajo en tu calendario. "
            f"Si necesitas más disponibilidad antes de la entrega, puedes ampliar tu jornada en la sección Personal.",
        )
    except Exception:  # noqa: BLE001
        return ("aviso", "No fue posible actualizar los bloques en el calendario en este momento.")


def reagendar_por_bloqueo(
    fecha_ini: date | None = None,
    fecha_fin: date | None = None,
    hora_ini: time | None = None,
    hora_fin: time | None = None,
) -> str:
    hoy = hoy_agenda()
    todos_bloqueos = _leer("bloqueo_horario")
    rangos_bloqueo_por_dia: dict[date, list[tuple[int, int]]] = {}

    def _add_blq(d_ini: date, d_fin: date, a_m: int, z_m: int):
        cur_d = max(d_ini, hoy)
        while cur_d <= d_fin:
            rangos_bloqueo_por_dia.setdefault(cur_d, []).append((a_m, z_m))
            cur_d += timedelta(days=1)

    for b in todos_bloqueos:
        bi = _fecha_ag(b.get("fecha_inicio"))
        if bi is None:
            continue
        bf = _fecha_ag(b.get("fecha_fin")) or bi
        a_m, z_m = _rango_bloqueo_minutos(b.get("hora_inicio"), b.get("hora_fin"))
        _add_blq(bi, bf, a_m, z_m)

    if fecha_ini is not None:
        bf_in = fecha_fin or fecha_ini
        b_ini_m, b_fin_m = _rango_bloqueo_minutos(hora_ini, hora_fin)
        _add_blq(fecha_ini, bf_in, b_ini_m, b_fin_m)

    if not rangos_bloqueo_por_dia:
        return "No hay bloqueos vigentes con sesiones que reagendar."

    min_f = min(rangos_bloqueo_por_dia.keys())
    max_f_blq = max(rangos_bloqueo_por_dia.keys())

    sesiones_candidatas = _leer(
        "sesion_programada",
        col_fecha="fecha_sesion",
        desde=min_f,
        hasta=max_f_blq + timedelta(days=120),
        orden="id_sesion",
    )

    afectadas = []
    for s in sesiones_candidatas:
        if (_a_texto(s.get("estado_sesion")) or "programada") != "programada":
            continue
        f_s = _fecha_ag(s.get("fecha_sesion"))
        sa = _min_ag(s.get("hora_inicio"))
        sz = _min_ag(s.get("hora_fin"))
        if f_s is None or sa is None or sz is None:
            continue
        blqs_dia = rangos_bloqueo_por_dia.get(f_s, [])
        if any(sa < bz and sz > ba for ba, bz in blqs_dia):
            afectadas.append(s)

    if not afectadas:
        return "Todo limpio: no había sesiones programadas chocando con bloqueos."

    for s in afectadas:
        ids_s = entero(s.get("id_sesion"))
        if ids_s is not None:
            sb().table("sesion_programada").delete().eq("id_sesion", ids_s).execute()

    proy_ids = sorted({entero(s.get("id_proyecto")) for s in afectadas if entero(s.get("id_proyecto")) is not None})
    proyectos_map = {
        entero(p.get("id_proyecto")): p
        for p in _leer("proyecto", "id_proyecto", proy_ids)
        if entero(p.get("id_proyecto")) is not None
    }
    horarios = _leer("horario_trabajo")
    if not [h for h in horarios if h.get("activo") is not False]:
        invalidar()
        return f"Se liberaron {len(afectadas)} sesión(es) bloqueada(s), pero no hay horario laboral activo para reagendar."

    max_fin = max(
        [_fecha_ag(p.get("fecha_termino_estimada")) or (max_f_blq + timedelta(days=30)) for p in proyectos_map.values()]
        + [max_f_blq + timedelta(days=90)]
    )
    ocu = ocupacion(
        hoy, max_fin,
        todos_bloqueos, _leer("tutoria"), _leer("tutoria_horario"),
        _leer("sesion_programada", col_fecha="fecha_sesion", desde=hoy, hasta=max_fin, orden="id_sesion"),
    )

    afectadas.sort(key=lambda s: -calcular_puntaje_prioridad_proyecto(proyectos_map.get(entero(s.get("id_proyecto")), {}), hoy))
    reagendadas = 0
    for s in afectadas:
        idp = entero(s.get("id_proyecto"))
        p = proyectos_map.get(idp, {})
        if norm_estado(p.get("estado_proyecto")) == ESTADO_TERMINADO:
            continue
        f_orig = _fecha_ag(s.get("fecha_sesion")) or hoy
        f_lim = _fecha_ag(p.get("fecha_termino_estimada")) or max_fin
        if f_lim < hoy:
            f_lim = max_fin
        dur = max(60, (_min_ag(s.get("hora_fin")) or 0) - (_min_ag(s.get("hora_inicio")) or DURACION_SESION_MIN))

        cur = max(f_orig, hoy)
        hueco_hallado = None
        while cur <= f_lim:
            h_libre = hueco_libre(cur, dur, horarios, ocu)
            if h_libre:
                hueco_hallado = (cur, h_libre)
                break
            cur += timedelta(days=1)

        if hueco_hallado:
            d_new, (a_new, z_new) = hueco_hallado
            ocu.setdefault(d_new, []).append((
                max(0, a_new - DESCANSO_BLOQUES_MIN),
                min(1440, z_new + DESCANSO_BLOQUES_MIN),
            ))
            sb().table("sesion_programada").insert({
                "id_proyecto": idp,
                "fecha_sesion": d_new.isoformat(),
                "hora_inicio": _hora_sql(a_new),
                "hora_fin": _hora_sql(z_new),
                "estado_sesion": "programada",
            }).execute()
            reagendadas += 1

    invalidar()
    sin_hueco = len(afectadas) - reagendadas
    msg = f"{reagendadas} sesión(es) reagendada(s) automáticamente en bloques de trabajo libres."
    if sin_hueco > 0:
        msg += f" {sin_hueco} sesión(es) no encontraron hueco disponible antes de su fecha límite."
    return msg


def marcar_sesion_realizada(id_sesion: int, realizada: bool):
    try:
        nuevo_estado = "realizada" if realizada else "programada"
        sb().table("sesion_programada").update({"estado_sesion": nuevo_estado}).eq("id_sesion", int(id_sesion)).execute()
        invalidar()
    except Exception as e:  # noqa: BLE001
        st.error(f"No se pudo actualizar el estado del bloque: {e}")


def sesiones_mes(anio: int, mes: int) -> list[dict]:
    clave = ("sesion_programada_mes", anio, mes)
    cache = ss.setdefault("_cache", {})
    if clave not in cache:
        try:
            ini = date(anio, mes, 1)
            fin = date(anio, mes, calendar.monthrange(anio, mes)[1])
            cache[clave] = _leer("sesion_programada", col_fecha="fecha_sesion", desde=ini, hasta=fin, orden="id_sesion")
        except Exception as e:  # noqa: BLE001
            ss.setdefault("_errores_db", {})["sesion_programada"] = str(e)
            cache[clave] = []
    return cache[clave]


def avance_por_etapa(idp: int | None, estado_norm: str, pe_df: pd.DataFrame, etapas_id: dict) -> tuple[str, float, pd.DataFrame]:
    total_etapas = max(len(etapas_id), len(ETAPAS_PROYECTO))
    if idp is None or pe_df.empty:
        pct_def = 100.0 if estado_norm == ESTADO_TERMINADO else 0.0
        et_def = "Despliegue" if estado_norm == ESTADO_TERMINADO else (etapas_id[1][0] if 1 in etapas_id else "Entrevista")
        return et_def, pct_def, pd.DataFrame(columns=["id_etapa", "etapa", "orden", "fecha_etapa"])

    sub = pe_df[pe_df["id_proyecto"].map(entero) == idp].copy()
    if sub.empty:
        pct_def = 100.0 if estado_norm == ESTADO_TERMINADO else 0.0
        et_def = "Despliegue" if estado_norm == ESTADO_TERMINADO else (etapas_id[1][0] if 1 in etapas_id else "Entrevista")
        return et_def, pct_def, pd.DataFrame(columns=["id_etapa", "etapa", "orden", "fecha_etapa"])

    filas = []
    max_ord = 0
    for r in sub.to_dict("records"):
        ide = entero(r.get("id_etapa"))
        nom, ord_i = etapas_id.get(ide, (f"Etapa {ide}", ide or 1))
        if ord_i > max_ord:
            max_ord = ord_i
        filas.append({
            "id_etapa": ide,
            "etapa": nom,
            "orden": ord_i,
            "fecha_etapa": limpio(r.get("fecha_etapa")),
        })
    hist = (
        pd.DataFrame(filas)
        .sort_values(["orden", "fecha_etapa"], ascending=[True, True], na_position="last")
        .reset_index(drop=True)
    )
    hoy = hoy_agenda()
    prev_fecha: date | None = None
    fechas_norm: list[str | None] = []
    for f_raw in hist["fecha_etapa"].tolist():
        f_dt = _fecha_ag(f_raw)
        if f_dt is not None:
            if f_dt > hoy:
                f_dt = hoy
            if prev_fecha is not None and f_dt < prev_fecha:
                f_dt = prev_fecha
            prev_fecha = f_dt
            fechas_norm.append(f_dt.isoformat())
        else:
            fechas_norm.append(None)
    hist["fecha_etapa"] = fechas_norm
    ultima = hist.iloc[-1]
    avance_calc = 100.0 if estado_norm == ESTADO_TERMINADO else float(min(100.0, (max_ord / total_etapas) * 100.0))
    return str(ultima["etapa"]), avance_calc, hist


def presupuesto_reconocido_proyecto(
    presupuesto_val: float,
    estado_norm: str,
    pe_df: pd.DataFrame,
    etapas_id: dict,
    idp: int | None,
) -> tuple[float, float]:
    base = max(0.0, float(presupuesto_val or 0.0))
    if base <= 0:
        return 0.0, 0.0

    max_ord = 0
    if idp is not None and not pe_df.empty:
        sub = pe_df[pe_df["id_proyecto"].map(entero) == idp]
        for r in sub.to_dict("records"):
            ide = entero(r.get("id_etapa"))
            _, ord_i = etapas_id.get(ide, (f"Etapa {ide}", ide or 1))
            if ord_i > max_ord:
                max_ord = ord_i

    if estado_norm == ESTADO_TERMINADO or max_ord >= 7:
        frac = 1.0
    elif max_ord >= 5:
        frac = 0.5
    else:
        frac = 0.0

    return base * frac, frac


def sincronizar_estado_por_etapas(idp: int, orden_max: int):
    try:
        if orden_max >= len(ETAPAS_PROYECTO):
            sb().table("proyecto").update({
                "estado_proyecto": ESTADO_TERMINADO,
                "fecha_termino_real": hoy_agenda().isoformat(),
            }).eq("id_proyecto", idp).execute()
            limpiar_sesiones_proyecto_finalizado(idp)
        elif orden_max >= 1:
            p_cur = sb().table("proyecto").select("estado_proyecto").eq("id_proyecto", idp).execute().data or []
            est_actual = norm_estado(p_cur[0].get("estado_proyecto")) if p_cur else ESTADO_POR_INICIAR
            if est_actual != ESTADO_EN_CURSO:
                sb().table("proyecto").update({
                    "estado_proyecto": ESTADO_EN_CURSO,
                    "fecha_termino_real": None,
                }).eq("id_proyecto", idp).execute()
        else:
            sb().table("proyecto").update({
                "estado_proyecto": ESTADO_POR_INICIAR,
                "fecha_termino_real": None,
            }).eq("id_proyecto", idp).execute()
    except Exception:  # noqa: BLE001
        pass


def proyectos_df() -> pd.DataFrame:
    p = consulta("proyecto").copy()
    c = consulta("cliente")
    pe = consulta("proyecto_etapa")
    etapas_id, _ = mapa_etapas()

    nombres = {}
    tipos = {}
    ruts = {}
    for r in c.to_dict("records"):
        idc = entero(r["id_cliente"])
        if idc is None:
            continue
        emp = limpio(r.get("nombre_empresa"))
        nombres[idc] = emp or limpio(r.get("nombre_cliente")) or f"Cliente {idc}"
        tipos[idc] = "Empresa" if emp else "Particular"
        ruts[idc] = _a_texto(r.get("rut"))

    p["id_cliente_i"] = p["id_cliente"].map(entero)
    p["cliente"] = p["id_cliente_i"].map(nombres).fillna("Proyecto personal")
    p["rut_cliente"] = p["id_cliente_i"].map(ruts).fillna("")
    p["tipo_cli"] = p["id_cliente_i"].map(tipos).fillna("Personal")

    estados_norm = []
    etapas_actuales = []
    avances = []
    pres_reconocidos = []
    pct_reconocidos = []

    for r in p.to_dict("records"):
        idp = entero(r["id_proyecto"])
        est = norm_estado(r["estado_proyecto"])
        et_nom, av_et, hist = avance_por_etapa(idp, est, pe, etapas_id)
        max_ord = int(hist["orden"].max()) if not hist.empty else 0
        if max_ord >= len(ETAPAS_PROYECTO) or est == ESTADO_TERMINADO:
            est = ESTADO_TERMINADO
            av_et = 100.0
        elif (max_ord >= 1 or av_et > 0) and est == ESTADO_POR_INICIAR:
            est = ESTADO_EN_CURSO

        pres_base = float(pd.to_numeric(r.get("presupuesto"), errors="coerce") or 0.0)
        m_rec, frac_rec = presupuesto_reconocido_proyecto(pres_base, est, pe, etapas_id, idp)

        estados_norm.append(est)
        etapas_actuales.append(et_nom)
        avances.append(av_et)
        pres_reconocidos.append(m_rec)
        pct_reconocidos.append(frac_rec * 100.0)

    p["estado"] = estados_norm
    p["etapa_actual"] = etapas_actuales
    p["avance"] = avances
    p["presupuesto_n"] = pd.to_numeric(p["presupuesto"], errors="coerce").fillna(0)
    p["presupuesto_reconocido"] = pres_reconocidos
    p["pct_reconocido"] = pct_reconocidos
    return p


def eventos_calendario_df(anio: int, mes: int) -> pd.DataFrame:
    _, ultimo_dia = calendar.monthrange(anio, mes)
    mes_ini = date(anio, mes, 1)
    mes_fin = date(anio, mes, ultimo_dia)
    filas = []

    tut = consulta("tutoria")
    th = consulta("tutoria_horario")
    tut_map = {}
    for r in tut.to_dict("records"):
        idt = entero(r.get("id_tutoria"))
        if idt is not None:
            ti = pd.to_datetime(r.get("fecha_inicio"), errors="coerce")
            tf = pd.to_datetime(r.get("fecha_fin"), errors="coerce")
            tut_map[idt] = (
                limpio(r.get("nombre")) or f"Tutoría #{idt}",
                ti.date() if not pd.isna(ti) else mes_ini,
                tf.date() if not pd.isna(tf) else mes_fin,
            )

    for h in th.to_dict("records"):
        idt = entero(h.get("id_tutoria"))
        if idt not in tut_map:
            continue
        nom_tut, t_ini, t_fin = tut_map[idt]
        ds = entero(h.get("dia_semana"))
        if ds is None:
            continue
        wd = dia_a_weekday(ds, t_ini, t_fin)
        cur = max(mes_ini, t_ini)
        fin = min(mes_fin, t_fin)
        while cur <= fin:
            if cur.weekday() == wd:
                filas.append({
                    "fecha": pd.Timestamp(cur),
                    "hora_inicio": hora_txt(h.get("hora_inicio")),
                    "hora_fin": hora_txt(h.get("hora_fin")),
                    "titulo": f"Tutoría: {nom_tut}",
                    "categoria": "Tutoría",
                    "detalle": "Horario recurrente",
                    "id_sesion": None,
                    "estado_sesion": "",
                })
            cur += timedelta(days=1)

    blq = consulta("bloqueo_horario")
    for b in blq.to_dict("records"):
        bi = pd.to_datetime(b.get("fecha_inicio"), errors="coerce")
        bf = pd.to_datetime(b.get("fecha_fin"), errors="coerce")
        if pd.isna(bi):
            continue
        d_ini = bi.date()
        d_fin = bf.date() if not pd.isna(bf) else d_ini
        cur = max(mes_ini, d_ini)
        fin = min(mes_fin, d_fin)
        tipo_b = (_a_texto(b.get("tipo")) or "Bloqueo").capitalize()
        mot_b = _a_texto(b.get("motivo"))
        while cur <= fin:
            filas.append({
                "fecha": pd.Timestamp(cur),
                "hora_inicio": hora_txt(b.get("hora_inicio")),
                "hora_fin": hora_txt(b.get("hora_fin")),
                "titulo": f"{tipo_b}: {mot_b}" if mot_b else tipo_b,
                "categoria": "Bloqueo",
                "detalle": mot_b or tipo_b,
                "id_sesion": None,
                "estado_sesion": "",
            })
            cur += timedelta(days=1)

    proy = consulta("proyecto")
    info_proy = {}
    for p in proy.to_dict("records"):
        idp_item = entero(p.get("id_proyecto"))
        if idp_item is not None:
            info_proy[idp_item] = (
                limpio(p.get("nombre_proyecto")) or "Proyecto",
                norm_estado(p.get("estado_proyecto")),
            )

    for s in sesiones_mes(anio, mes):
        est_s = _a_texto(s.get("estado_sesion")).lower() or "programada"
        if est_s == "cancelada":
            continue
        idp = entero(s.get("id_proyecto"))
        fch = pd.to_datetime(s.get("fecha_sesion"), errors="coerce")
        if idp is None or pd.isna(fch) or not (mes_ini <= fch.date() <= mes_fin):
            continue
        nom_p_item, est_p_item = info_proy.get(idp, ("Proyecto", ESTADO_EN_CURSO))
        if est_p_item == ESTADO_TERMINADO and est_s == "programada":
            continue
        cod = codigo_proyecto(idp)
        hecho = est_s == "realizada"
        filas.append({
            "fecha": pd.Timestamp(fch.date()),
            "hora_inicio": hora_txt(s.get("hora_inicio")),
            "hora_fin": hora_txt(s.get("hora_fin")),
            "titulo": f"{'✓ ' if hecho else ''}{cod} · {nom_p_item}",
            "categoria": "Sesión de trabajo",
            "detalle": "Bloque realizado ✓" if hecho else f"Bloque de trabajo · {cod}",
            "id_sesion": entero(s.get("id_sesion")),
            "estado_sesion": est_s,
        })

    for p in proy.to_dict("records"):
        nom_p = limpio(p.get("nombre_proyecto")) or "Proyecto"
        ft = pd.to_datetime(p.get("fecha_termino_estimada"), errors="coerce")
        if not pd.isna(ft) and mes_ini <= ft.date() <= mes_fin:
            filas.append({
                "fecha": pd.Timestamp(ft.date()),
                "hora_inicio": "18:00",
                "hora_fin": "",
                "titulo": f"Entrega: {nom_p}",
                "categoria": "Entrega",
                "detalle": "Fecha de entrega",
                "id_sesion": None,
                "estado_sesion": "",
            })

    if not filas:
        return pd.DataFrame(columns=["fecha", "hora_inicio", "hora_fin", "titulo", "categoria", "detalle", "id_sesion", "estado_sesion"])
    return pd.DataFrame(filas)


# ══════════════════════════════════════════════════════════════════════
#  ESTILOS
# ══════════════════════════════════════════════════════════════════════
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp li, .stApp button {
    font-family: 'Inter', sans-serif !important;
}
.stApp { background: #fafafd; }
[data-testid="stHeader"], #MainMenu, footer { display: none !important; }
[data-testid="stElementContainer"]:has(> style), .element-container:has(> style) { display: none !important; }

[data-testid="stCharCounter"],
[data-testid="InputInstructions"],
small:has-text("Press Enter"),
div[data-testid="stTextInput"] small {
    display: none !important;
}

.block-container, [data-testid="stMainBlockContainer"] {
    padding: 28px 28px 24px 28px !important; max-width: 1380px !important;
}
[data-testid="stVerticalBlock"] { gap: 20px; }
[data-testid="stHorizontalBlock"] { gap: 24px; }

[data-testid="stSidebar"] {
    background: #fff; border-right: 1px solid #e5e7f0;
    width: 224px !important; min-width: 224px !important; max-width: 224px !important;
}
[data-testid="stSidebar"] > div:first-child { width: 224px; }
[data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }
[data-testid="stSidebarContent"] { padding: 28px 20px; }
[data-testid="stSidebarUserContent"] { padding: 0 !important; width: 100% !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 6px; align-items: stretch !important; }
[data-testid="stSidebar"] [data-testid="stImage"] {
    width: 100%;
    display: flex;
    justify-content: center;
    align-items: center;
    margin: 0 auto 14px;
}
[data-testid="stSidebar"] [data-testid="stImage"] img {
    display: block;
    margin: 0 auto;
}
.st-key-logo_sidebar {
    width: 100%;
    display: flex;
    justify-content: center;
    align-items: center;
}
.st-key-logo_sidebar [data-testid="stVerticalBlock"] {
    width: 100%;
    align-items: center;
}
.st-key-logo_sidebar [data-testid="stImage"] {
    margin: 0 auto 14px;
}
.admin-id {
    display: flex; align-items: center; justify-content: flex-start;
    gap: 12px; width: 100%; box-sizing: border-box;
    padding: 0 12px; margin: 4px 0 14px;
    font-size: 11px; font-weight: 700; letter-spacing: .04em; color: #131e3a;
}
[data-testid="stSidebar"] [data-testid="element-container"],
[data-testid="stSidebar"] .stButton,
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
    width: 100% !important;
    margin-left: 0 !important;
    margin-right: 0 !important;
}
[data-testid="stSidebar"] button {
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 12px !important;
    height: 44px; min-height: 44px; width: 100% !important;
    padding: 0 12px !important;
    margin: 0 !important;
    border: none !important; border-radius: 12px !important; box-shadow: none !important;
    text-align: left !important;
}
[data-testid="stSidebar"] button > div {
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 12px !important;
    width: 100% !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] { background: #fff !important; color: #5b6472 !important; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover { background: #f3f4f9 !important; color: #20243c !important; }
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] { background: #8ea4c4 !important; color: #131e3a !important; }
[data-testid="stSidebar"] button p { font-size: 13px !important; font-weight: 500; margin: 0 !important; text-align: left !important; }
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] p { font-weight: 600; }
.nota {
    background: #fafafd; border: 1px solid #e5e7f0; border-radius: 12px;
    padding: 16px; display: flex; flex-direction: column; gap: 10px;
    margin: 14px 0; width: 100%; box-sizing: border-box;
}
.nota b { font-size: 12px; font-weight: 600; color: #20243c; }
.nota span { font-size: 11px; line-height: 1.6; color: #5b6472; }

[data-testid="stMain"] button { height: 44px; min-height: 44px; border-radius: 12px !important; }
[data-testid="stMain"] button p { font-size: 13px !important; font-weight: 600; margin: 0; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] { background: #fff !important; border: 1px solid #e5e7f0 !important; color: #20243c !important; }
[data-testid="stMain"] [data-testid="stBaseButton-primary"] { background: #131e3a !important; border: none !important; color: #fff !important; }
[data-testid="stMain"] [data-testid="stBaseButton-primary"] p { color: #fff !important; }
[data-testid="stDownloadButton"] button { background: #fff !important; border: 1px solid #e5e7f0 !important; color: #20243c !important; box-shadow: 0 1px 2px rgba(0,0,0,.05); }

[class*="st-key-tabs_"] [data-testid="stHorizontalBlock"] { gap: 8px; justify-content: flex-start; }
[class*="st-key-tabs_"] [data-testid="stColumn"] { flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }
[class*="st-key-tabs_"] button { height: 36px !important; min-height: 36px !important; border-radius: 999px !important; padding: 0 16px !important; }
[class*="st-key-tabs_"] [data-testid="stBaseButton-primary"] { background: #131e3a !important; }

.banner { border-radius: 12px; padding: 16px 20px; background: #fff; border: 1px solid #e5e7f0; }
.banner .t { font-size: 30px; font-weight: 600; color: #20243c; line-height: normal; }
.banner .d { margin-top: 8px; font-size: 14px; line-height: 1.5; color: #5b6472; }
.banner-error { background: #fff2f0; border-color: #fff2f0; }
.banner-error .d { color: #b8211a; }
.banner-ok { background: #ecfdf3; border-color: #ecfdf3; }
.banner-ok .d { color: #067647; }
.titulo { font-size: 30px; font-weight: 600; color: #20243c; line-height: 1.2; }
.subtitulo { margin-top: 8px; font-size: 14px; line-height: 1.5; color: #5b6472; }

[class*="st-key-panel"] { background: #fff; border: 1px solid #e5e7f0; border-radius: 20px; padding: 24px; box-shadow: 0 4px 20px rgba(41,38,92,.02); overflow: visible; }
.panel-h { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding-bottom: 4px; }
.panel-t { font-size: 20px; font-weight: 600; color: #20243c; }
.panel-d { margin-top: 6px; font-size: 12px; line-height: 1.5; color: #5b6472; }
.sec-t { font-size: 20px; font-weight: 600; color: #20243c; }
.ctx { font-size: 11px; color: #5b6472; }
.nota-pie { font-size: 11px; line-height: 1.5; color: #5b6472; }
.divisor { height: 1px; background: #e5e7f0; }
.sec-title { font-size: 16px; font-weight: 600; color: #20243c; }
.sec-sub { margin-top: 6px; font-size: 13px; color: #5b6472; }
.form-head { display: flex; justify-content: space-between; align-items: center; padding-bottom: 8px; border-bottom: 1px solid #e5e7f0; }
.form-title { font-size: 20px; font-weight: 600; color: #20243c; }
.form-sub { margin-top: 6px; font-size: 13px; color: #5b6472; }
.form-req { font-size: 11px; color: #5b6472; }
.form-hint { font-size: 11px; color: #5b6472; }
.ayuda { font-size: 11px; color: #5b6472; margin-top: -8px; }
.msg-error { font-size: 11px; line-height: 1.5; color: #d92d20; margin-top: -12px; }
.msg-info { font-size: 11px; line-height: 1.5; color: #5b6472; margin-top: -12px; }

[data-testid="stWidgetLabel"] { margin-bottom: -4px; }
[data-testid="stWidgetLabel"] p { font-size: 13px !important; font-weight: 500; color: #20243c; }
div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] > div {
    background: #fafafd !important; border: 1px solid #e5e7f0 !important; border-radius: 12px !important;
    min-height: 48px; box-shadow: none !important;
}
div[data-baseweb="input"]:focus-within, div[data-baseweb="textarea"]:focus-within,
div[data-baseweb="select"] > div:focus-within { border-color: #131e3a !important; }
div[data-baseweb="base-input"] { background: transparent !important; border: none !important; }
input, textarea { font-size: 13px !important; color: #20243c !important; }
input::placeholder, textarea::placeholder { color: #757a90 !important; opacity: 1; }
div[data-baseweb="select"] div { font-size: 13px; }
[data-testid="stFileUploader"] section { border: 1.5px dashed #c9d3e6; border-radius: 16px; background: #fafafd; padding: 28px; }
[data-testid="stFileUploader"] small { font-size: 11px; }

.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
.kpi { background: #fff; border: 1px solid #e5e7f0; border-radius: 20px; padding: 22px; display: flex; flex-direction: column; gap: 14px; }
.kpi .l { font-size: 13px; color: #5b6472; }
.kpi .v { font-size: 36px; font-weight: 600; color: #20243c; line-height: 1.1; }
.kpi .c { font-size: 11px; line-height: 1.5; color: #5b6472; }
.kpi.p { background: #405474; border-color: #131e3a; }
.kpi.p .l, .kpi.p .v { color: #fff; }
.kpi.p .c { color: #c9d9ee; }
.chip { display: inline-block; background: #eef2f8; color: #405474; border-radius: 8px; padding: 6px 10px; font-size: 11px; font-weight: 500; }
.aviso { display: flex; align-items: center; gap: 10px; background: #eef2f8; color: #405474; border-radius: 12px; padding: 12px 16px; font-size: 12px; line-height: 1.5; }
.badge { display: inline-block; border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 600; white-space: nowrap; }
.b-curso { background: #e6ebf3; color: #405474; }
.b-term { background: #e3f4ee; color: #1e896f; }
.b-ini { background: #eef2f8; color: #5b6472; }
.b-alta { background: #fff2f0; color: #b8211a; }
.b-media { background: #fff6e5; color: #a15c00; }
.b-baja { background: #eef2f8; color: #405474; }
.b-emp { background: #e6ebf3; color: #405474; }
.b-alu { background: #e3f4ee; color: #1e896f; }
.b-per { background: #f3f0ff; color: #5b43b5; }

.lista { width: 100%; }
.lista .fila { display: grid; align-items: center; gap: 16px; padding: 14px 8px; border-bottom: 1px solid #eef0f6; font-size: 13px; color: #20243c; transition: background .15s ease; }
.lista .fila:not(.cab):hover { background: #f8f9fc; border-radius: 10px; }
.lista .cab { padding: 10px 8px; font-size: 11px; font-weight: 600; color: #5b6472; text-transform: uppercase; letter-spacing: .03em; border-bottom: 1px solid #e5e7f0; background: #fafafd; border-radius: 10px 10px 0 0; }
.lista .fila:last-child { border-bottom: none; }
.lista .sub { font-size: 11px; color: #5b6472; margin-top: 2px; }
.lista .nom { font-weight: 600; color: #131e3a; }
.cols-proy { grid-template-columns: 2.4fr 1.1fr 1fr .9fr 1.2fr 1fr 1.2fr; }
.cols-cli { grid-template-columns: .95fr 1.9fr 1fr 2fr 1.5fr .8fr; }
.cols-tut { grid-template-columns: .6fr 2.2fr 1.1fr 1.1fr .9fr 1.3fr; }
.cols-jor { grid-template-columns: .9fr 1.4fr 1.3fr 1fr; }
.cols-blq { grid-template-columns: 1fr 1.7fr 1.3fr 1.2fr; }
.barra { height: 8px; border-radius: 4px; background: #ebecf4; overflow: hidden; }
.barra > i { display: block; height: 100%; border-radius: 4px; background: #405474; }
.resumen-lista { padding-top: 14px; font-size: 12px; color: #5b6472; }

.donut-wrap { display: flex; align-items: center; gap: 32px; }
.donut { width: 190px; height: 190px; border-radius: 50%; position: relative; flex: none; }
.donut > div { position: absolute; inset: 24px; border-radius: 50%; background: #fff; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; }
.donut b { font-size: 34px; font-weight: 600; color: #20243c; line-height: 1; }
.donut span { font-size: 11px; color: #5b6472; }
.leyenda { display: flex; flex-direction: column; gap: 22px; }
.leyenda .it .n { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #5b6472; }
.leyenda .it .n i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.leyenda .it .v { margin-top: 6px; font-size: 18px; font-weight: 600; color: #20243c; }
.grp { display: flex; flex-direction: column; gap: 14px; margin-bottom: 20px; }
.grp .gl { font-size: 12px; color: #5b6472; }
.brow { display: grid; grid-template-columns: 150px 1fr 126px; gap: 14px; align-items: center; }
.brow .bl { font-size: 12px; color: #5b6472; }
.brow .bv { text-align: right; font-size: 13px; font-weight: 600; color: #20243c; }
.brow .tr { height: 12px; border-radius: 4px; background: #ebecf4; overflow: hidden; }
.brow .tr > i { display: block; height: 100%; border-radius: 4px; }
.mini { background: #fafafd; border: 1px solid #e5e7f0; border-radius: 14px; padding: 16px; text-align: center; }
.mini .l { font-size: 12px; color: #5b6472; }
.mini .v { margin-top: 6px; font-size: 22px; font-weight: 600; color: #20243c; }
.grande { font-size: 40px; font-weight: 600; color: #20243c; line-height: 1.1; }
.tres { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }

.proy-card-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.proy-code { font-size: 12px; font-weight: 600; color: #5b6472; margin-right: 8px; }
.proy-title { font-size: 22px; font-weight: 600; color: #20243c; }
.proy-sub { font-size: 13px; color: #5b6472; margin-top: 6px; }
.proy-meta { display: grid; grid-template-columns: 1.2fr 1fr 1.1fr 1.6fr; gap: 20px; align-items: end; margin: 14px 0; }
.proy-meta .ml { font-size: 11px; color: #5b6472; margin-bottom: 4px; }
.proy-meta .mv { font-size: 14px; font-weight: 600; color: #20243c; }
.proy-pres-box { background: #f6f7fb; border-radius: 14px; padding: 16px 20px; margin: 10px 0 14px; }
.proy-pres-box .pl { font-size: 11px; color: #5b6472; }
.proy-pres-box .pv { font-size: 24px; font-weight: 600; color: #20243c; margin-top: 4px; }
.etapas-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.etapas-bar b { font-size: 13px; font-weight: 600; color: #20243c; }
.etapas-bar span { font-size: 12px; color: #5b6472; }

[class*="st-key-etapas_fila_"] {
    overflow: visible !important;
    padding-bottom: 6px !important;
}
[class*="st-key-etapas_fila_"] [data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
    gap: 8px !important;
    overflow-x: auto !important;
    overflow-y: visible !important;
    padding-bottom: 6px !important;
}
[class*="st-key-etapas_fila_"] [data-testid="stColumn"] {
    flex: 1 1 0px !important;
    min-width: 118px !important;
    width: 14.28% !important;
    overflow: visible !important;
}
[class*="st-key-etapas_fila_"] button {
    height: 36px !important;
    min-height: 36px !important;
    padding: 0 6px !important;
}
[class*="st-key-etapas_fila_"] button p {
    font-size: 12px !important;
}

.etapa-tile {
    border: 1px solid #e5e7f0;
    border-radius: 12px;
    padding: 10px 10px 12px 10px;
    background: #fff;
    min-height: 84px;
    height: auto;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 8px;
}
.etapa-tile.actual { border: 1.5px solid #405474; background: #f4f7fc; }
.etapa-tile .et-top { display: flex; align-items: center; gap: 6px; font-size: 11.5px; font-weight: 600; color: #20243c; line-height: 1.3; word-break: break-word; }
.etapa-tile .et-chk { width: 17px; height: 17px; border-radius: 5px; display: inline-flex; align-items: center; justify-content: center; font-size: 10px; font-weight: 700; flex: none; }
.etapa-tile .et-chk.done { background: #3b4f73; color: #fff; border: 1px solid #3b4f73; }
.etapa-tile .et-chk.curr { background: #fff; border: 1.5px solid #20243c; }
.etapa-tile .et-chk.pend { background: #fff; border: 1px solid #cfd5e2; }
.etapa-tile .et-sub { font-size: 10.5px; line-height: 1.35; color: #5b6472; white-space: normal; }
.etapa-tile.actual .et-sub { color: #3b4f73; font-weight: 500; }

.cal { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); border: 1px solid #e5e7f0; border-radius: 16px; overflow: hidden; background: #fff; width: 100%; }
.cal .dh { padding: 10px 6px; font-size: 12px; font-weight: 600; color: #5b6472; background: #fafafd; border-bottom: 1px solid #e5e7f0; text-align: center; }
.cal .dc { min-height: 124px; padding: 8px; border-right: 1px solid #eef0f6; border-bottom: 1px solid #eef0f6; display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.cal .dc:nth-child(7n) { border-right: none; }
.cal .dc.fuera { background: #fafafd; }
.cal .dn { font-size: 12px; font-weight: 600; color: #20243c; margin-bottom: 2px; }
.cal .dc.fuera .dn { color: #b3b8c8; }
.cal .dc.hoy .dn { background: #131e3a; color: #fff; border-radius: 999px; width: 22px; height: 22px; display: flex; align-items: center; justify-content: center; }
.ev { font-size: 11px; line-height: 1.35; border-radius: 6px; padding: 4px 6px; white-space: normal; word-break: break-word; }
.ev-prog { background: #e6ebf3; color: #405474; }
.ev-real { background: #e3f4ee; color: #1e896f; }
.ev-canc { background: #fff2f0; color: #b8211a; }
.ev-ent { background: #fff6e5; color: #a15c00; border-left: 3px solid #f2d900; font-weight: 600; }
.mes-t { font-size: 20px; font-weight: 600; color: #20243c; text-align: center; padding-top: 8px; }
.bloque-dia-card { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 16px; border: 1px solid #e5e7f0; border-radius: 12px; background: #fafafd; margin-bottom: 8px; }
.bloque-dia-card.hecho { background: #f2fbf7; border-color: #bfe6d6; }

.pie { padding-top: 12px; font-size: 11px; color: #5b6472; }
.pie span { margin-right: 28px; }

.auth-bg .stApp, .stApp:has(.auth-marca) { background: #f7f8fc; }
.auth-head { display: flex; justify-content: space-between; align-items: center; height: 96px; }
.auth-head .marca { display: flex; align-items: center; gap: 10px; }
.auth-head .marca-t { font-size: 25px; font-weight: 700; color: #20243c; }
.auth-head .sep { width: 1px; height: 22px; background: #e5e7f0; }
.auth-head .marca-s { font-size: 13px; color: #5b6472; }
.auth-head .ayuda-h { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 500; color: #5b6472; margin: 0; }
.st-key-card_elige, .st-key-card_login {
    background: #131e3a; border: 1px solid #e5e7f0; border-radius: 24px; padding: 40px !important;
    box-shadow: 0 16px 48px rgba(41,38,92,.04); margin: 24px auto 0;
}
.st-key-card_elige { max-width: 820px; }
.st-key-card_login { max-width: 480px; }
.st-key-card_login [data-testid="stVerticalBlock"], .st-key-card_elige > div > [data-testid="stVerticalBlock"] { gap: 24px; }
.bienv { display: flex; flex-direction: column; align-items: center; gap: 12px; text-align: center; }
.pill { background: #131e3a; border: 1px solid #405474; color: #fff; border-radius: 100px; padding: 6px 12px; font-size: 11px; font-weight: 600; letter-spacing: .04em; }
.bienv h1 { font-size: 34px; font-weight: 400; color: #f2d900; line-height: 1.25; margin: 0; padding: 0; }
.bienv p { font-size: 15px; color: #c9d9ee; line-height: 1.5; margin: 0; }
.pres { display: flex; flex-direction: column; align-items: center; gap: 16px; text-align: center; }
.pres .tile { width: 56px; height: 56px; border-radius: 16px; background: #f0efff; display: flex; align-items: center; justify-content: center; color: #131e3a; }
.pres .eb { font-size: 11px; font-weight: 600; color: #fff; letter-spacing: .06em; }
.pres h2 { font-size: 28px; font-weight: 400; color: #f2d900; line-height: 1.2; margin: 0; padding: 0; }
.pres p { font-size: 14px; color: #fff; line-height: 1.55; margin: 0; max-width: 380px; }
.st-key-perfil_cliente, .st-key-perfil_admin { border-radius: 16px; padding: 28px !important; }
.st-key-perfil_cliente { background: #fff; border: 1px solid #8ea4c4; }
.st-key-perfil_admin { background: #fafafd; border: 1px solid #dce7fa; }
.st-key-perfil_cliente [data-testid="stVerticalBlock"], .st-key-perfil_admin [data-testid="stVerticalBlock"] { gap: 24px; }
.pf .tile { width: 48px; height: 48px; border-radius: 12px; background: #131e3a; color: #fff; display: flex; align-items: center; justify-content: center; }
.pf h3 { font-size: 22px; font-weight: 600; color: #20243c; margin: 16px 0 10px; padding: 0; }
.pf p { font-size: 14px; line-height: 1.6; color: #131e3a; margin: 0; min-height: 45px; }
.st-key-btn_cliente [data-testid^="stBaseButton"] { background: #f2d900 !important; border: 1px solid #f2d900 !important; color: #131e3a !important; justify-content: space-between !important; height: 48px; }
.st-key-btn_admin [data-testid^="stBaseButton"] { background: #131e3a !important; border: 1px solid #dce7fa !important; color: #f2d900 !important; justify-content: space-between !important; height: 48px; }
.st-key-btn_cliente button p { color: #131e3a !important; }
.st-key-btn_admin button p { color: #f2d900 !important; }
.st-key-card_login [data-testid="stForm"] { border: none !important; padding: 0 !important; background: transparent !important; }
.st-key-card_login [data-testid="stWidgetLabel"] p { color: #f2d900 !important; font-weight: 600; }
.st-key-card_login input { height: 52px; }
.st-key-li_clave_admin button,
.st-key-li_clave_cliente button {
    color: #405474 !important;
}
.st-key-li_clave_admin button span,
.st-key-li_clave_cliente button span {
    color: #405474 !important;
}
.st-key-li_clave_admin button:not([aria-pressed="true"]) span,
.st-key-li_clave_cliente button:not([aria-pressed="true"]) span {
    display: none !important;
}
.st-key-li_clave_admin button:not([aria-pressed="true"])::before,
.st-key-li_clave_cliente button:not([aria-pressed="true"])::before {
    content: "\\e8f5";
    font-family: "Material Symbols Rounded";
    font-size: 20px;
}
.st-key-li_clave_admin button[aria-pressed="true"] span,
.st-key-li_clave_cliente button[aria-pressed="true"] span {
    display: none !important;
}
.st-key-li_clave_admin button[aria-pressed="true"]::before,
.st-key-li_clave_cliente button[aria-pressed="true"]::before {
    content: "\\e8f4";
    font-family: "Material Symbols Rounded";
    font-size: 20px;
}
.st-key-card_login [data-testid="stBaseButton-primaryFormSubmit"] { background: #fff !important; color: #131e3a !important; height: 52px; min-height: 52px; width: 100%; border-radius: 12px !important; border: none !important; }
.st-key-card_login [data-testid="stBaseButton-primaryFormSubmit"] p { color: #131e3a !important; font-size: 14px !important; font-weight: 600; }
.st-key-card_login [data-testid="stBaseButton-secondary"] { background: transparent !important; border: none !important; color: #c9d9ee !important; box-shadow: none; }
.st-key-card_login [data-testid="stBaseButton-secondary"] p { color: #c9d9ee !important; font-size: 13px !important; font-weight: 500; }
.err-login { display: flex; align-items: center; gap: 10px; background: #fef2f2; border: 1px solid #fecaca; border-radius: 12px; padding: 12px 14px; color: #dc2626; font-size: 13px; font-weight: 500; line-height: 1.5; }
.aviso-acceso { display: flex; align-items: center; justify-content: center; gap: 8px; padding-top: 20px; border-top: 1px solid #405474; font-size: 11px; color: #c9d9ee; }
.trust { display: flex; align-items: center; justify-content: center; gap: 7px; margin-top: 20px; font-size: 12px; color: #5b6472; }
.pie-auth { display: flex; justify-content: center; gap: 24px; padding: 28px 0 8px; font-size: 12px; color: #5b6472; }

.cli-head { display: flex; align-items: center; gap: 10px; }
.cli-head .marca-t { font-size: 20px; font-weight: 700; color: #20243c; }

@media (max-width: 900px) {
    .kpis { grid-template-columns: repeat(2, 1fr); }
    .tres { grid-template-columns: 1fr; }
    .proy-meta { grid-template-columns: 1fr 1fr; }
    .donut-wrap { flex-direction: column; align-items: flex-start; }
    .lista .cab { display: none; }
    .lista .fila { grid-template-columns: 1fr; gap: 6px; }
    .cal { grid-template-columns: repeat(1, minmax(0, 1fr)); }
}
@media (max-width: 600px) {
    .kpis { grid-template-columns: 1fr; }
    .proy-meta { grid-template-columns: 1fr; }
    .block-container, [data-testid="stMainBlockContainer"] { padding: 18px 16px 20px 16px !important; }
    .st-key-card_elige, .st-key-card_login { padding: 24px !important; }
    .auth-head { flex-wrap: wrap; height: auto; gap: 10px; padding-bottom: 12px; }
    .auth-head .marca-t { font-size: 20px; }
    .cli-head .marca-t { font-size: 17px; }
}

@media (min-width: 769px) {
    [data-testid="stSidebar"],
    [data-testid="stSidebar"][aria-expanded="false"],
    [data-testid="stSidebar"][aria-expanded="true"] {
        display: flex !important;
        visibility: visible !important;
        transform: translateX(0px) !important;
        margin-left: 0px !important;
        position: relative !important;
        width: 224px !important;
        min-width: 224px !important;
        max-width: 224px !important;
        z-index: 99 !important;
    }
    .st-key-admin_mobile_nav {
        display: none !important;
    }
}

@media (max-width: 768px) {
    [data-testid="stSidebar"] { display: none !important; }
    .st-key-admin_mobile_nav { display: block !important; margin-bottom: 12px; }
    .st-key-admin_mobile_nav > [data-testid="stVerticalBlock"] { gap: 8px; }
    .st-key-admin_mobile_menu_toggle button {
        width: 48px !important; min-width: 48px; padding: 0 !important;
        justify-content: center !important;
    }
    .st-key-admin_mobile_menu_toggle button p { font-size: 0 !important; }
    .st-key-admin_mobile_menu_toggle button [data-testid="stIconMaterial"] {
        font-size: 24px !important;
    }
    .st-key-admin_mobile_menu {
        background: #fff; border: 1px solid #e5e7f0; border-radius: 12px;
        padding: 12px; box-shadow: 0 4px 16px rgba(41,38,92,.08);
    }
    .st-key-admin_mobile_menu [data-testid="stElementContainer"],
    .st-key-admin_mobile_menu button { width: 100% !important; }
}
</style>
"""


def css_errores(errores: dict) -> str:
    if not errores:
        return ""
    sel = []
    for k in errores:
        sel += [
            f'.st-key-{k} [data-baseweb="input"]',
            f'.st-key-{k} [data-baseweb="textarea"]',
            f'.st-key-{k} [data-baseweb="select"] > div',
        ]
    return "<style>" + ",".join(sel) + "{border-color:#b8211a !important;}</style>"


# ══════════════════════════════════════════════════════════════════════
#  COMPONENTES REUTILIZABLES
# ══════════════════════════════════════════════════════════════════════
def badge_estado(estado: str) -> str:
    estado_n = norm_estado(estado)
    etiqueta = ETIQUETA_ESTADO.get(estado_n, estado_n)
    clase = {ESTADO_EN_CURSO: "b-curso", ESTADO_TERMINADO: "b-term"}.get(estado_n, "b-ini")
    return f'<span class="badge {clase}">● {esc(etiqueta)}</span>'


def badge_prioridad(p) -> str:
    p = limpio(p)
    if not p:
        return '<span class="ctx">—</span>'
    clase = {"alta": "b-alta", "media": "b-media"}.get(str(p).strip().lower(), "b-baja")
    return f'<span class="badge {clase}">{esc(p)}</span>'


def badge_tipo_cliente(t: str) -> str:
    clase = {"Empresa": "b-emp", "Particular": "b-alu"}.get(t, "b-per")
    return f'<span class="badge {clase}">{esc(t)}</span>'


def encabezado(titulo: str, desc: str):
    md(f'<div><div class="titulo">{esc(titulo)}</div><div class="subtitulo">{esc(desc)}</div></div>')


def banner(titulo: str, texto: str | None = None, tipo: str = "base"):
    clase = {"error": "banner-error", "ok": "banner-ok"}.get(tipo, "")
    d = f'<div class="d">{esc(texto)}</div>' if texto else ""
    md(f'<div class="banner {clase}"><div class="t">{esc(titulo)}</div>{d}</div>')


def panel_cab(titulo: str, desc: str | None = None, derecha: str = ""):
    d = f'<div class="panel-d">{desc}</div>' if desc else ""
    md(f'<div class="panel-h"><div><div class="panel-t">{esc(titulo)}</div>{d}</div>{derecha}</div>')


def kpi(label: str, valor: str, ctx: str = "", primario: bool = False) -> str:
    return (
        f'<div class="kpi{" p" if primario else ""}"><div class="l">{esc(label)}</div>'
        f'<div class="v">{esc(valor)}</div><div class="c">{esc(ctx)}</div></div>'
    )


def tabs(clave: str, opciones: list[str], etiquetas: dict | None = None):
    ss.setdefault(clave, opciones[0])
    with st.container(key=f"tabs_{clave}"):
        cols = st.columns(len(opciones))
        for col, o in zip(cols, opciones):
            with col:
                st.button(
                    (etiquetas or {}).get(o, o),
                    key=f"{clave}_{o}",
                    type="primary" if ss[clave] == o else "secondary",
                    on_click=poner,
                    args=(clave, o),
                )
    return ss[clave]


def pie_admin():
    md('<div class="pie"><span>Privacidad</span><span>Términos de uso</span><span>Español · ES</span></div>')


def mensaje_error(clave: str):
    m = ss.get("errores", {}).get(clave)
    if m:
        md(f'<div class="msg-error">{esc(m)}</div>')


def selectbox_op(label, clave, opciones, placeholder, formato=None, disabled=False):
    st.selectbox(
        label, options=list(opciones), key=clave, index=None,
        placeholder=placeholder, format_func=formato or str, disabled=disabled,
    )
    mensaje_error(clave)


def valida_correo(s: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", _a_texto(s)))


def normalizar_telefono_cl(tel: str | None) -> str | None:
    digs = re.sub(r"\D", "", _a_texto(tel))
    if not digs:
        return None
    if digs.startswith("0056"):
        digs = digs[2:]
    if len(digs) == 11 and digs.startswith("56"):
        local = digs[2:]
    elif len(digs) == 12 and digs.startswith("560"):
        local = digs[3:]
    elif len(digs) == 10 and digs.startswith("0"):
        local = digs[1:]
    elif len(digs) == 9:
        local = digs
    else:
        return None
    if len(local) != 9 or local[0] == "0":
        return None
    if local.startswith("9"):
        return f"+56 9 {local[1:5]} {local[5:]}"
    return f"+56 {local[:2]} {local[2:5]} {local[5:]}"


def valida_telefono(s: str) -> bool:
    return normalizar_telefono_cl(s) is not None


def _clave_telefono(tel: str | None) -> str:
    norm = normalizar_telefono_cl(tel)
    if norm:
        return re.sub(r"\D", "", norm)
    return re.sub(r"\D", "", _a_texto(tel))


def telefono_asignado_a_otro_cliente(
    tel_norm: str | None,
    id_cliente_actual: int | None = None,
    rut_actual: str | None = None,
) -> bool:
    clave_obj = _clave_telefono(tel_norm)
    if not clave_obj:
        return False
    try:
        filas = sb().table("cliente").select("id_cliente, rut, telefono_cliente").execute().data or []
    except Exception:  # noqa: BLE001
        filas = consulta("cliente").to_dict("records")
    rut_cmp_act = limpia_rut_cmp(rut_actual) if rut_actual else ""
    for r in filas:
        clave_r = _clave_telefono(r.get("telefono_cliente"))
        if not clave_r or clave_r != clave_obj:
            continue
        if id_cliente_actual is not None and entero(r.get("id_cliente")) == id_cliente_actual:
            continue
        if rut_cmp_act and limpia_rut_cmp(r.get("rut")) == rut_cmp_act:
            continue
        return True
    return False


# ══════════════════════════════════════════════════════════════════════
#  SESIÓN
# ══════════════════════════════════════════════════════════════════════
def resolver_correo_admin(identificador: str) -> tuple[str | None, dict]:
    txt = _a_texto(identificador)
    if not txt:
        return None, {}
    if "@" in txt:
        if not valida_correo(txt):
            return None, {}
        mail = txt.lower()
    else:
        rut_norm = parsear_rut_chileno(txt)
        if not rut_norm:
            return None, {}
        rut_cmp = limpia_rut_cmp(rut_norm)
        mail = None
        try:
            adm_rows = sb().table("administrador").select("*").execute().data or []
            for r in adm_rows:
                r_rut = limpia_rut_cmp(r.get("rut"))
                if r_rut and r_rut == rut_cmp:
                    mail = _a_texto(r.get("correo")).lower() or None
                    break
        except Exception:  # noqa: BLE001
            pass
        if not mail:
            return None, {"rut": rut_norm}
    return mail, {"correo": mail}


def login_admin(identificador: str, clave: str) -> bool:
    if not _a_texto(identificador) or not (clave or ""):
        return False
    correo, extra = resolver_correo_admin(identificador)
    if not correo:
        return False
    try:
        res = sb().auth.sign_in_with_password({"email": correo, "password": clave})
        uid = res.user.id
        adm = sb().table("administrador").select("*").eq("auth_user_id", uid).execute().data
        if adm:
            info_adm = adm[0]
            ss["rol"], ss["usuario"] = "admin", {
                "id_admin": info_adm.get("id_admin"),
                "auth_user_id": uid,
                "rut": info_adm.get("rut") or extra.get("rut") or "",
                "nombre": info_adm.get("nombre") or "Jorge",
                "correo": info_adm.get("correo") or correo,
                "telefono": info_adm.get("telefono") or "",
            }
            return True
        sb().auth.sign_out()
    except Exception:  # noqa: BLE001
        pass
    return False


def login_cliente(rut_txt: str) -> bool:
    rut_fmt = parsear_rut_chileno(rut_txt)
    if not rut_fmt:
        return False
    rut_cmp = limpia_rut_cmp(rut_fmt)
    try:
        filas = sb().table("cliente").select("*").execute().data or []
    except Exception:  # noqa: BLE001
        return False
    for f in filas:
        db_fmt = formato_rut_con_puntos_y_guion(f.get("rut")) or norm_rut(f.get("rut"))
        if db_fmt == rut_fmt or limpia_rut_cmp(f.get("rut")) == rut_cmp:
            ss["rol"], ss["usuario"] = "cliente", f
            return True
    return False


def cerrar_sesion():
    try:
        sb().auth.sign_out()
    except Exception:  # noqa: BLE001
        pass
    for k in list(ss.keys()):
        del ss[k]
    ss["pantalla"] = "inicio"


# ══════════════════════════════════════════════════════════════════════
#  ACCESO
# ══════════════════════════════════════════════════════════════════════
def cabecera_auth():
    md(
        f'<div class="auth-head auth-marca"><div class="marca">{logo_html(72)}'
        f'<span class="marca-t">Analitica Soluciones</span><span class="sep"></span>'
        f'<span class="marca-s">Portal de acceso</span></div>'
        f'<div class="ayuda-h">{svg("help", 18)}¿Necesitas ayuda?</div></div>'
    )


def pie_auth(con_pie: bool = True):
    md(f'<div class="trust">{svg("shield", 15)}Un solo portal. El acceso que necesitas.</div>')
    if con_pie:
        md('<div class="pie-auth"><span>Privacidad</span><span>Términos de uso</span><span>Español · ES</span></div>')


def pg_inicio():
    cabecera_auth()
    with st.container(key="card_elige"):
        md(
            '<div class="bienv"><span class="pill">TE DAMOS LA BIENVENIDA</span>'
            '<h1>¿Eres cliente o administrador?</h1>'
            '<p>Elige tu perfil para continuar a tu espacio.</p></div>'
        )
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            with st.container(key="perfil_cliente"):
                md(
                    f'<div class="pf"><div class="tile">{svg("user", 24, "#fff")}</div>'
                    '<h3>Soy cliente</h3>'
                    '<p>Acceda a su espacio personal para consultar sus proyectos y avances.</p></div>'
                )
                with st.container(key="btn_cliente"):
                    st.button("Acceder como cliente", icon=":material/arrow_forward:",
                              use_container_width=True, on_click=ir, args=("login_cliente",))
        with c2:
            with st.container(key="perfil_admin"):
                md(
                    f'<div class="pf"><div class="tile">{svg("shield", 24, "#fff")}</div>'
                    '<h3>Soy administrador</h3>'
                    '<p>Administra clientes, proyectos, etapas y horarios desde un solo lugar.</p></div>'
                )
                with st.container(key="btn_admin"):
                    st.button("Acceder como administrador", icon=":material/arrow_forward:",
                              use_container_width=True, on_click=ir, args=("login_admin",))
    pie_auth()


def pg_login(rol: str):
    es_admin = rol == "admin"
    k_correo = f"li_correo_{rol}"
    k_clave = f"li_clave_{rol}"
    k_intentos = f"_login_intentos_{rol}"
    k_bloqueo = f"_login_bloqueo_hasta_{rol}"

    ahora = datetime.now()
    bloqueo_hasta = ss.get(k_bloqueo)
    segundos_restantes = (
        int(math.ceil((bloqueo_hasta - ahora).total_seconds()))
        if isinstance(bloqueo_hasta, datetime) and bloqueo_hasta > ahora
        else 0
    )
    if bloqueo_hasta is not None and segundos_restantes <= 0:
        ss[k_bloqueo] = None
        ss[k_intentos] = 0

    cabecera_auth()
    error = ss.get("login_error") == rol
    if error or segundos_restantes > 0:
        st.markdown(css_errores({k_correo: 1, k_clave: 1}), unsafe_allow_html=True)

    with st.container(key="card_login"):
        if es_admin:
            md(
                f'<div class="pres"><div class="tile">{svg("shield", 26)}</div>'
                '<span class="eb">ACCESO DE ADMINISTRADOR</span><h2>Gestiona tu portal</h2>'
                '<p>Introduce tu RUT y contraseña para acceder al panel de administración.</p></div>'
            )
        else:
            md(
                f'<div class="pres"><div class="tile">{svg("user", 26)}</div>'
                '<span class="eb">ACCESO DE CLIENTE</span><h2>Tu espacio te espera</h2>'
                '<p>Ingresa tu RUT para consultar tus proyectos y avances.</p></div>'
            )
        dos_p = ":" if (error or segundos_restantes > 0) else ""
        with st.form(f"form_login_{rol}"):
            if es_admin:
                ident = st.text_input(
                    f"RUT{dos_p}", key=k_correo, max_chars=12,
                    placeholder="Ej: 12.345.678-9",
                )
                clave = st.text_input(
                    f"Contraseña{dos_p}", key=k_clave, type="password",
                    placeholder="Introduce tu contraseña",
                )
            else:
                ident = st.text_input(
                    f"RUT{dos_p}",
                    key=k_correo,
                    max_chars=12,
                    placeholder="Ej: 12.345.678-9",
                )
                clave = ""
            if segundos_restantes > 0:
                texto_blq = (
                    f"Has superado el límite de 5 intentos fallidos. "
                    f"Intenta nuevamente en {segundos_restantes} segundo(s)."
                )
                md(f'<div class="err-login">{svg("alert", 18)}<span>{esc(texto_blq)}</span></div>')
            elif error:
                texto = (
                    "RUT o contraseña inválidos. Revise sus credenciales."
                    if es_admin else
                    "Ingresa un RUT válido con puntos y guion (Ej: 12.345.678-9) registrado en el sistema."
                )
                intentos_act = int(ss.get(k_intentos, 0))
                restantes = max(0, 5 - intentos_act)
                if 0 < intentos_act < 5:
                    texto = f"{texto} (Te quedan {restantes} intento(s))."
                md(f'<div class="err-login">{svg("alert", 18)}<span>{esc(texto)}</span></div>')
            enviar = st.form_submit_button(
                "Acceder a mi espacio",
                type="primary",
                icon=":material/arrow_forward:",
                use_container_width=True,
                disabled=segundos_restantes > 0,
            )
        components.html(
            f"""
            <script>
            (function() {{
                var selector = '.st-key-{k_correo} input';
                function formatearRut(raw) {{
                    var limpio = (raw || '').toUpperCase().replace(/[^0-9K]/g, '');
                    if (!limpio) return '';
                    if (limpio.length === 1) {{
                        return limpio === 'K' ? '' : limpio;
                    }}
                    var cuerpo = limpio.slice(0, -1).replace(/[^0-9]/g, '').slice(0, 8);
                    var dv = limpio.slice(-1);
                    if (!cuerpo) return '';
                    var cuerpoFmt = cuerpo.replace(/\\B(?=(\\d{{3}})+(?!\\d))/g, '.');
                    return cuerpoFmt + '-' + dv;
                }}
                function fijarValorReact(el, valor) {{
                    var desc = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value');
                    el.__asRutLock = true;
                    try {{
                        if (desc && desc.set) {{
                            desc.set.call(el, valor);
                        }} else {{
                            el.value = valor;
                        }}
                        el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    }} finally {{
                        el.__asRutLock = false;
                    }}
                }}
                function enlazar() {{
                    var doc;
                    try {{ doc = window.parent.document; }} catch (e) {{ doc = document; }}
                    var el = doc.querySelector(selector);
                    if (!el || el.__asRutBound) return;
                    el.__asRutBound = true;
                    el.setAttribute('maxlength', '12');
                    el.setAttribute('inputmode', 'text');

                    el.addEventListener('keydown', function(e) {{
                        if (e.ctrlKey || e.metaKey || e.altKey) return;
                        var nav = ['Backspace', 'Delete', 'Tab', 'Enter', 'Escape', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'];
                        if (nav.indexOf(e.key) !== -1) return;
                        if (e.key.length === 1) {{
                            if (!/^[0-9kK.\\-]$/.test(e.key)) {{
                                e.preventDefault();
                                return;
                            }}
                            if (/^[0-9kK]$/.test(e.key) && el.selectionStart === el.selectionEnd) {{
                                var utiles = (el.value || '').replace(/[^0-9kK]/g, '');
                                if (utiles.length >= 9) {{
                                    e.preventDefault();
                                }}
                            }}
                        }}
                    }});

                    el.addEventListener('input', function() {{
                        if (el.__asRutLock) return;
                        var nuevo = formatearRut(el.value);
                        if (nuevo.length > 12) nuevo = nuevo.slice(0, 12);
                        if (nuevo !== el.value) {{
                            fijarValorReact(el, nuevo);
                        }}
                    }});
                }}
                enlazar();
                try {{
                    var pDoc = window.parent.document;
                    if (!pDoc.__asRutObserver_{rol} && pDoc.body) {{
                        var obs = new MutationObserver(enlazar);
                        obs.observe(pDoc.body, {{ childList: true, subtree: true }});
                        pDoc.__asRutObserver_{rol} = obs;
                    }}
                }} catch (e) {{}}
            }})();
            </script>
            """,
            height=0,
            width=0,
        )
        st.button("Volver al inicio", icon=":material/arrow_back:", on_click=ir, args=("inicio",),
                  key="volver_inicio", use_container_width=True)
        if es_admin:
            md(f'<div class="aviso-acceso">{svg("lock", 14)}Acceso exclusivo para personal autorizado.</div>')

    if enviar:
        if segundos_restantes > 0:
            st.rerun()
        ok = login_admin(ident or "", clave or "") if es_admin else login_cliente(ident or "")
        if ok:
            ss[k_intentos] = 0
            ss[k_bloqueo] = None
            ss["login_error"] = None
            ss["pantalla"] = "dashboard" if es_admin else "cliente_inicio"
            invalidar()
        else:
            intentos_nuevo = int(ss.get(k_intentos, 0)) + 1
            ss[k_intentos] = intentos_nuevo
            if intentos_nuevo >= 5:
                ss[k_bloqueo] = datetime.now() + timedelta(seconds=60)
            ss["login_error"] = rol
        st.rerun()
    pie_auth(con_pie=es_admin)


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · barra lateral
# ══════════════════════════════════════════════════════════════════════
def alternar_menu_admin_movil():
    ss["admin_menu_movil_abierto"] = not ss["admin_menu_movil_abierto"]


def sidebar_admin():
    with st.container(key="admin_mobile_nav"):
        st.button(
            "Abrir menú de administración" if not ss["admin_menu_movil_abierto"] else "Cerrar menú",
            key="admin_mobile_menu_toggle",
            icon=":material/menu:" if not ss["admin_menu_movil_abierto"] else ":material/close:",
            on_click=alternar_menu_admin_movil,
        )
        if ss["admin_menu_movil_abierto"]:
            with st.container(key="admin_mobile_menu"):
                md(f'<div class="admin-id">{svg("shield", 14, NAVY)}<span>ADMINISTRACIÓN</span></div>')
                for pid, nombre, icono in NAV_ADMIN:
                    st.button(
                        nombre, key=f"admin_mobile_nav_{pid}", icon=icono,
                        type="primary" if ss["pantalla"] == pid else "secondary",
                        on_click=ir, args=(pid,),
                    )
                st.button(
                    "Cerrar sesión", key="admin_mobile_nav_logout",
                    icon=":material/logout:", on_click=cerrar_sesion,
                )

    with st.sidebar:
        render_logo_centrado(width=112)
        md(f'<div class="admin-id">{svg("shield", 14, NAVY)}<span>ADMINISTRACIÓN</span></div>')
        for pid, nombre, icono in NAV_ADMIN:
            st.button(
                nombre, key=f"nav_{pid}", icon=icono, use_container_width=True,
                type="primary" if ss["pantalla"] == pid else "secondary",
                on_click=ir, args=(pid,),
            )
        md('<div style="height:max(18px, calc(100vh - 960px))"></div>')
        md(
            f'<div class="nota">{svg("spark", 18, "#20243c")}<b>Todo bajo control</b>'
            '<span>Tus clientes, tus proyectos y su avance en un solo lugar.</span></div>'
        )
        st.button("Cerrar sesión", key="nav_logout", icon=":material/logout:",
                  use_container_width=True, on_click=cerrar_sesion)


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · listas HTML
# ══════════════════════════════════════════════════════════════════════
def lista_proyectos(df: pd.DataFrame):
    if df.empty:
        md('<div class="ctx" style="padding:24px 0;text-align:center">No hay proyectos para mostrar.</div>')
        return
    filas = (
        '<div class="lista"><div class="fila cab cols-proy"><div>Proyecto</div><div>Tipo</div>'
        '<div>Estado</div><div>Prioridad</div><div>Fechas</div><div>Presupuesto</div><div>Avance</div></div>'
    )
    for r in df.to_dict("records"):
        av = float(r["avance"])
        et_txt = limpio(r.get("etapa_actual"))
        cod = codigo_proyecto(r.get("id_proyecto"))
        sub_proy = esc(r["cliente"]) + (f" · {esc(et_txt)}" if et_txt else "")
        rec_val = float(r.get("presupuesto_reconocido") or 0.0)
        pres_sub = f'<div class="sub">Reconocido: {clp(rec_val)}</div>' if rec_val > 0 else ""
        filas += (
            f'<div class="fila cols-proy"><div><div class="nom"><span class="proy-code">{esc(cod)}</span>{esc(r["nombre_proyecto"])}</div>'
            f'<div class="sub">{sub_proy}</div></div>'
            f'<div>{esc(limpio(r["tipo_proyecto"]) or "—")}</div>'
            f'<div>{badge_estado(r["estado"])}</div><div>{badge_prioridad(r["prioridad_proyecto"])}</div>'
            f'<div><div>{fecha_txt(r["fecha_inicio"])}</div><div class="sub">Entrega {fecha_txt(r["fecha_termino_estimada"])}</div></div>'
            f'<div>{clp(r["presupuesto_n"]) if r["presupuesto_n"] else "—"}{pres_sub}</div>'
            f'<div><div class="barra"><i style="width:{av:.0f}%"></i></div><div class="sub">{av:.0f} %</div></div></div>'
        )
    filas += "</div>"
    md(filas)
    total = df["presupuesto_n"].sum()
    rec_total = df["presupuesto_reconocido"].sum() if "presupuesto_reconocido" in df.columns else 0.0
    md(
        f'<div class="resumen-lista">{len(df)} proyectos · Presupuesto base {clp(total)}'
        + (f' · Reconocido por hitos {clp(rec_total)}' if rec_total > 0 else "")
        + "</div>"
    )


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Inicio
# ══════════════════════════════════════════════════════════════════════
def pg_dashboard():
    p = proyectos_df()
    u_adm = ss.get("usuario") or {}
    primer_nombre = (_a_texto(u_adm.get("nombre")) or "Jorge").split(" ")[0] or "Jorge"

    c1, c2 = st.columns([6, 1.6], vertical_alignment="center")
    with c1:
        encabezado(f"Hola, {primer_nombre}", "Resumen ejecutivo de financiamiento, cartera y proyectos.")
    with c2:
        st.button("Registrar proyecto", icon=":material/add:", type="primary",
                  use_container_width=True, on_click=ir, args=("registrar",))

    n = {e: int((p["estado"] == e).sum()) for e in ESTADOS_FORM}
    total = len(p)
    avance_prom = float(p["avance"].mean()) if total else 0.0
    pres_total = float(p["presupuesto_n"].sum())
    pres_reconocido = float(p["presupuesto_reconocido"].sum())

    md(
        '<div class="kpis">'
        + kpi("Total de proyectos", str(total), f"Avance promedio: {avance_prom:.0f} %", True)
        + kpi("En curso", str(n[ESTADO_EN_CURSO]), "Proyectos con trabajo activo")
        + kpi("Terminado", str(n[ESTADO_TERMINADO]), "Proyectos entregados")
        + kpi("Ganancias reconocidas", clp(pres_reconocido), f"Cartera base: {clp(pres_total)}")
        + "</div>"
    )

    with st.container(key="panel_inicio_proyectos"):
        panel_cab("Resumen de proyectos", f"Detalle de los {total} proyectos registrados en el sistema.")
        lista_proyectos(p.sort_values("fecha_inicio", ascending=False, na_position="last"))

    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Registrar proyecto
# ══════════════════════════════════════════════════════════════════════
def limpiar_registro():
    for k in ("f_nombre", "f_objetivo", "f_presupuesto"):
        ss[k] = ""
    for k in ("f_cliente", "f_prioridad", "f_frecuencia", "f_origen", "f_impacto",
              "f_urgencia", "f_factibilidad", "f_estado", "f_termino"):
        ss[k] = None
    ss["f_tipo"] = TIPOS_PROYECTO[0]
    ss["f_etapa_ini"] = ETAPAS_PROYECTO[0][1]
    ss["f_inicio"] = date.today()


def cancelar_registro():
    limpiar_registro()
    ss["errores"] = {}
    ss["resultado"] = None


def parsear_presupuesto(texto):
    if texto is None:
        return None, None
    t = str(texto).strip().replace("$", "").replace(" ", "")
    if not t:
        return None, None
    msg = "Introduce un presupuesto mayor que cero."
    try:
        v = float(t.replace(".", "").replace(",", "."))
    except ValueError:
        return None, msg
    return (None, msg) if v <= 0 else (v, None)


def registrar_proyecto():
    s = ss
    if s.get("_enviando_proyecto"):
        return
    s["_enviando_proyecto"] = True
    try:
        err: dict[str, str] = {}
        tipo = s.get("f_tipo")
        if not (s.get("f_nombre") or "").strip():
            err["f_nombre"] = "Ingresa el nombre del proyecto."
        if not (s.get("f_objetivo") or "").strip():
            err["f_objetivo"] = "Describe el objetivo del proyecto."
        for k in ("f_tipo", "f_prioridad", "f_frecuencia", "f_urgencia", "f_estado"):
            if s.get(k) is None:
                err[k] = "Selecciona una opción."
        if es_tipo(tipo, "continuidad") and s.get("f_origen") is None:
            err["f_origen"] = "Selecciona una opción."
        if s.get("f_inicio") is None:
            err["f_inicio"] = "Selecciona la fecha de inicio."
        if s.get("f_inicio") and s.get("f_termino") and s["f_termino"] < s["f_inicio"]:
            err["f_termino"] = "La fecha de entrega no puede ser anterior a la fecha de inicio."
        presupuesto, e_pres = parsear_presupuesto(s.get("f_presupuesto", ""))
        if not (s.get("f_presupuesto") or "").strip():
            err["f_presupuesto"] = "Ingresa el presupuesto del proyecto."
        elif e_pres:
            err["f_presupuesto"] = e_pres

        id_cli_nuevo = entero(s.get("f_cliente"))
        nom_nuevo = (s.get("f_nombre") or "").strip()
        if not err and nom_nuevo:
            try:
                existentes = sb().table("proyecto").select("id_proyecto, id_cliente, nombre_proyecto").execute().data or []
            except Exception:  # noqa: BLE001
                existentes = consulta("proyecto").to_dict("records")
            nom_cmp = nom_nuevo.lower()
            for ex in existentes:
                if entero(ex.get("id_cliente")) == id_cli_nuevo and _a_texto(ex.get("nombre_proyecto")).lower() == nom_cmp:
                    err["f_nombre"] = (
                        "Ya existe un proyecto con ese nombre para este cliente."
                        if id_cli_nuevo is not None
                        else "Ya existe un proyecto personal con ese nombre."
                    )
                    break

        s["errores"] = err
        if err:
            s["resultado"] = None
            return

        crit_vals = [s.get(k) for k in ("f_frecuencia", "f_impacto", "f_urgencia", "f_factibilidad")]
        puntaje = sum(x for x in crit_vals if x is not None) if any(x is not None for x in crit_vals) else None

        etapa_sel = s.get("f_etapa_ini") or "Entrevista"
        orden_sel = next((ord_i for ord_i, nom in ETAPAS_PROYECTO if nom == etapa_sel), 1)
        estado_final = norm_estado(s["f_estado"])
        if orden_sel >= len(ETAPAS_PROYECTO):
            estado_final = ESTADO_TERMINADO
        elif orden_sel >= 1 and estado_final == ESTADO_POR_INICIAR:
            estado_final = ESTADO_EN_CURSO

        hoy = hoy_agenda()
        fecha_etapa_ini = min(s["f_inicio"], hoy).isoformat()

        payload = {
            "id_cliente": id_cli_nuevo,
            "id_proyecto_origen": entero(s.get("f_origen")) if es_tipo(tipo, "continuidad") else None,
            "nombre_proyecto": nom_nuevo,
            "objetivo": s["f_objetivo"].strip(),
            "tipo_proyecto": tipo,
            "prioridad_proyecto": s["f_prioridad"],
            "frecuencia": entero(s.get("f_frecuencia")),
            "impacto": entero(s.get("f_impacto")),
            "urgencia": entero(s.get("f_urgencia")),
            "factibilidad": entero(s.get("f_factibilidad")),
            "puntaje_prioridad": puntaje,
            "estado_proyecto": estado_final,
            "fecha_inicio": s["f_inicio"].isoformat(),
            "fecha_termino_estimada": s["f_termino"].isoformat() if s.get("f_termino") else None,
            "fecha_termino_real": hoy.isoformat() if estado_final == ESTADO_TERMINADO else None,
            "presupuesto": presupuesto,
        }
        try:
            res_ins = sb().table("proyecto").insert(payload).execute()
            fila_creada = (res_ins.data or [{}])[0]
            nuevo_id_proy = entero(fila_creada.get("id_proyecto"))
            if nuevo_id_proy is not None:
                _, por_nom = mapa_etapas()
                filas_et = []
                for ord_i, nom_et in ETAPAS_PROYECTO:
                    if ord_i <= orden_sel:
                        ide = por_nom.get(nom_et.lower()) or ord_i
                        filas_et.append({
                            "id_proyecto": nuevo_id_proy,
                            "id_etapa": ide,
                            "fecha_etapa": fecha_etapa_ini,
                        })
                if filas_et:
                    try:
                        sb().table("proyecto_etapa").insert(filas_et).execute()
                    except Exception:  # noqa: BLE001
                        pass

            res_agenda = None
            if nuevo_id_proy is not None:
                if estado_final == ESTADO_TERMINADO:
                    limpiar_sesiones_proyecto_finalizado(nuevo_id_proy)
                else:
                    res_agenda = agendar_proyectos([nuevo_id_proy])

            fila_sheet = {**payload, "tipo_registro": "proyecto", "id_registro": nuevo_id_proy or "", "nombre": payload["nombre_proyecto"]}
            ok_sheet, msg_sheet = guardar_en_planilla_automatico("planilla", fila_sheet)

            partes_msg = ["¡Listo! El proyecto se registró correctamente."]
            if res_agenda and res_agenda[1]:
                partes_msg.append(res_agenda[1])
            if msg_sheet:
                partes_msg.append(msg_sheet)

            invalidar()
            limpiar_registro()
            s["resultado"] = ("ok" if (ok_sheet or not msg_sheet) else "aviso", " ".join(partes_msg))
        except Exception:  # noqa: BLE001
            s["resultado"] = ("error", "No pudimos registrar el proyecto en este momento. Revisa los datos e inténtalo nuevamente.")
    finally:
        s["_enviando_proyecto"] = False


def pg_registrar():
    err = ss.setdefault("errores", {})
    res = ss.get("resultado")
    st.markdown(css_errores(err), unsafe_allow_html=True)

    if err:
        banner("Registrar proyecto", "Revisa los campos nuevamente: hay datos incorrectos o campos sin completar.", "error")
    elif res and res[0] == "ok":
        banner("Registrar proyecto", res[1], "ok")
    elif res and res[0] == "error":
        banner("Registrar proyecto", res[1], "error")
    elif res and res[0] == "aviso":
        banner("Registrar proyecto", res[1], "base")
    else:
        banner("Registrar proyecto")

    c = consulta("cliente")
    p = consulta("proyecto")
    clientes = {}
    for r in c.to_dict("records"):
        idc = entero(r["id_cliente"])
        if idc is not None:
            nombre = limpio(r.get("nombre_empresa")) or limpio(r.get("nombre_cliente")) or f"Cliente {idc}"
            rut_str = limpio(r.get("rut"))
            clientes[idc] = f"{nombre} ({rut_str or idc})"
    proyectos = {entero(r["id_proyecto"]): limpio(r["nombre_proyecto"]) or "Sin nombre" for r in p.to_dict("records")}

    with st.container(key="panel_registro"):
        md(
            '<div class="form-head"><div><div class="form-title">Información del proyecto</div>'
            '<div class="form-sub">Define los datos generales, los plazos y el presupuesto.</div></div>'
            '<div class="form-req">* Campos obligatorios</div></div>'
        )
        a, b = st.columns([354, 726])
        with a:
            selectbox_op("Cliente (opcional para proyectos personales).", "f_cliente", clientes,
                         "Selecciona un cliente registrado", lambda i: clientes.get(i, str(i)))
        with b:
            st.text_input("Nombre del proyecto *", key="f_nombre", placeholder="Ingresa el nombre del proyecto")
            mensaje_error("f_nombre")

        st.text_area("Objetivo del proyecto *", key="f_objetivo", height=88,
                     placeholder="Describe el propósito del proyecto y el resultado que se espera alcanzar")
        mensaje_error("f_objetivo")

        tipo_actual = ss.get("f_tipo", "Aplicación web")
        a, b, c3 = st.columns(3)
        with a:
            st.selectbox("Tipo de proyecto *", TIPOS_PROYECTO, key="f_tipo", index=0)
            mensaje_error("f_tipo")
        with b:
            selectbox_op("Prioridad del proyecto *", "f_prioridad", PRIORIDADES, "Selecciona una opción")
        with c3:
            selectbox_op("Frecuencia *", "f_frecuencia", ESCALA_1_5, "Selecciona un valor del 1 al 5")

        a, b, c3, d = st.columns([288, 248, 248, 248])
        with a:
            selectbox_op("Proyecto de origen", "f_origen", proyectos, "Selecciona un proyecto existente",
                         lambda i: proyectos.get(i, str(i)), disabled=not es_tipo(tipo_actual, "continuidad"))
            md('<div class="msg-info">Solo para proyectos de tipo Continuidad.</div>')
        with b:
            selectbox_op("Impacto (opcional)", "f_impacto", ESCALA_1_5, "Selecciona un valor del 1 al 5")
        with c3:
            selectbox_op("Urgencia *", "f_urgencia", ESCALA_1_5, "Selecciona un valor del 1 al 5")
        with d:
            selectbox_op("Factibilidad (opcional)", "f_factibilidad", ESCALA_1_5, "Selecciona un valor del 1 al 5")

        md('<div class="ayuda">Mayor prioridad y urgencia asignan más horas de trabajo en el horario laboral.</div>')
        crit = [ss.get(k) for k in ("f_frecuencia", "f_impacto", "f_urgencia", "f_factibilidad")]
        if all(x is not None for x in crit):
            md(f'<div class="aviso">{svg("info", 18)}Puntaje de prioridad estimado: <b>{sum(crit)}</b> de 20.</div>')

        e1, e2 = st.columns(2)
        with e1:
            selectbox_op(
                "Estado del proyecto *", "f_estado", ESTADOS_FORM, "Selecciona el estado del proyecto",
                formato=lambda x: ETIQUETA_ESTADO.get(x, str(x)),
            )
        with e2:
            st.selectbox(
                "Etapa inicial", [x[1] for x in ETAPAS_PROYECTO], index=0, key="f_etapa_ini",
            )

        md('<div class="divisor"></div>')
        md('<div><div class="sec-title">Planificación y presupuesto</div>'
           '<div class="sec-sub">Establece el período de trabajo y el importe previsto.</div></div>')
        a, b = st.columns(2)
        with a:
            st.date_input("Fecha de inicio *", key="f_inicio", value=date.today(), format="DD/MM/YYYY")
            mensaje_error("f_inicio")
        with b:
            st.date_input("Fecha de entrega", key="f_termino", value=None, format="DD/MM/YYYY")
            mensaje_error("f_termino")
        md('<div class="ayuda">La fecha de entrega debe ser igual o posterior a la fecha de inicio.</div>')
        a, _ = st.columns(2)
        with a:
            st.text_input("Presupuesto *", key="f_presupuesto", placeholder="Ej: 150000")
            mensaje_error("f_presupuesto")

        md('<div class="divisor"></div>')
        h, b1, b2 = st.columns([7.4, 0.95, 1.8], vertical_alignment="center")
        with h:
            md('<div class="form-hint">Revisa la información antes de registrar el proyecto.</div>')
        with b1:
            st.button("Cancelar", key="btn_cancelar", use_container_width=True, on_click=cancelar_registro)
        with b2:
            st.button(
                "Registrar proyecto",
                key="btn_registrar",
                type="primary",
                icon=":material/add:",
                use_container_width=True,
                on_click=registrar_proyecto,
                disabled=bool(ss.get("_enviando_proyecto", False)),
            )
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Cargar planillas (flujo bidireccional seguro)
# ══════════════════════════════════════════════════════════════════════
PLANILLA_GENERAL_SHEET = "planilla"


def registrar_carga_log(nombre_archivo: str, tipo_plantilla: str, estado_carga: str, filas_total: int, errores: list[str]):
    try:
        sb().table("carga_plantilla").insert({
            "nombre_archivo": nombre_archivo,
            "tipo_plantilla": tipo_plantilla,
            "estado_carga": estado_carga,
            "filas_total": int(filas_total),
            "filas_error": int(len(errores)),
            "detalle_errores": errores[:50] if errores else None,
        }).execute()
    except Exception:  # noqa: BLE001
        pass


def _normalizar_df_consolidado(df: pd.DataFrame | None) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=COLUMNAS_CONSOLIDADAS)
    out = df.copy()
    out.columns = [str(c).strip().lower() for c in out.columns]
    out = out.replace(r"^\s*$", pd.NA, regex=True).dropna(how="all")
    for col in COLUMNAS_CONSOLIDADAS:
        if col not in out.columns:
            out[col] = pd.NA
    out = out[COLUMNAS_CONSOLIDADAS].copy()
    return out


def construir_dataframe_planilla_bd() -> pd.DataFrame:
    filas: list[dict] = []

    for r in consulta("cliente").to_dict("records"):
        filas.append({
            "tipo_registro": "cliente",
            "id_registro": entero(r.get("id_cliente")),
            "rut": _a_texto(r.get("rut")),
            "nombre": _a_texto(r.get("nombre_cliente")),
            "empresa": _a_texto(r.get("nombre_empresa")),
            "correo": _a_texto(r.get("correo_cliente")),
            "telefono": _a_texto(r.get("telefono_cliente")),
            "region": _a_texto(r.get("region_cliente")),
            "comuna": _a_texto(r.get("comuna_cliente")),
            "objetivo": "",
            "tipo_proyecto": "",
            "prioridad_proyecto": "",
            "frecuencia": "",
            "urgencia": "",
            "estado_proyecto": "",
            "fecha_inicio": "",
            "fecha_termino_estimada": "",
            "hora_inicio": "",
            "hora_fin": "",
            "presupuesto": "",
        })

    for r in consulta("proyecto").to_dict("records"):
        filas.append({
            "tipo_registro": "proyecto",
            "id_registro": entero(r.get("id_proyecto")),
            "rut": "",
            "nombre": _a_texto(r.get("nombre_proyecto")),
            "empresa": "",
            "correo": "",
            "telefono": "",
            "region": "",
            "comuna": "",
            "objetivo": _a_texto(r.get("objetivo")),
            "tipo_proyecto": _a_texto(r.get("tipo_proyecto")),
            "prioridad_proyecto": _a_texto(r.get("prioridad_proyecto")),
            "frecuencia": entero(r.get("frecuencia")) or "",
            "urgencia": entero(r.get("urgencia")) or "",
            "estado_proyecto": norm_estado(r.get("estado_proyecto")),
            "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
            "fecha_termino_estimada": fecha_txt(r.get("fecha_termino_estimada")),
            "hora_inicio": "",
            "hora_fin": "",
            "presupuesto": _a_texto(r.get("presupuesto")),
        })

    tut = consulta("tutoria")
    th = consulta("tutoria_horario")
    for r in tut.to_dict("records"):
        idt = entero(r.get("id_tutoria"))
        sub_h = th[th["id_tutoria"].map(entero) == idt] if not th.empty else pd.DataFrame()
        if sub_h.empty:
            filas.append({
                "tipo_registro": "tutoria",
                "id_registro": idt,
                "rut": "",
                "nombre": _a_texto(r.get("nombre")),
                "empresa": "",
                "correo": "",
                "telefono": "",
                "region": "",
                "comuna": "",
                "objetivo": "",
                "tipo_proyecto": "",
                "prioridad_proyecto": "",
                "frecuencia": "",
                "urgencia": "",
                "estado_proyecto": "Activa",
                "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
                "fecha_termino_estimada": fecha_txt(r.get("fecha_fin")),
                "hora_inicio": "",
                "hora_fin": "",
                "presupuesto": "",
            })
        else:
            for h in sub_h.to_dict("records"):
                ds = entero(h.get("dia_semana"))
                dia_lbl = etiqueta_dia_tutoria(ds, r.get("fecha_inicio"), r.get("fecha_fin"))
                filas.append({
                    "tipo_registro": "tutoria",
                    "id_registro": idt,
                    "rut": "",
                    "nombre": f"{_a_texto(r.get('nombre')) or 'Tutoría'} ({dia_lbl})".strip(),
                    "empresa": "",
                    "correo": "",
                    "telefono": "",
                    "region": "",
                    "comuna": "",
                    "objetivo": "",
                    "tipo_proyecto": "",
                    "prioridad_proyecto": "",
                    "frecuencia": "",
                    "urgencia": "",
                    "estado_proyecto": "Activa",
                    "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
                    "fecha_termino_estimada": fecha_txt(r.get("fecha_fin")),
                    "hora_inicio": hora_txt(h.get("hora_inicio")),
                    "hora_fin": hora_txt(h.get("hora_fin")),
                    "presupuesto": "",
                })

    for r in consulta("bloqueo_horario").to_dict("records"):
        filas.append({
            "tipo_registro": "bloqueo_horario",
            "id_registro": entero(r.get("id_bloqueo")),
            "rut": "",
            "nombre": _a_texto(r.get("motivo")) or (_a_texto(r.get("tipo")) or "Bloqueo"),
            "empresa": "",
            "correo": "",
            "telefono": "",
            "region": "",
            "comuna": "",
            "objetivo": "",
            "tipo_proyecto": _a_texto(r.get("tipo")),
            "prioridad_proyecto": "",
            "frecuencia": "",
            "urgencia": "",
            "estado_proyecto": "Bloqueado",
            "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
            "fecha_termino_estimada": fecha_txt(r.get("fecha_fin")),
            "hora_inicio": hora_txt(r.get("hora_inicio")),
            "hora_fin": hora_txt(r.get("hora_fin")),
            "presupuesto": "",
        })

    if not filas:
        return pd.DataFrame(columns=COLUMNAS_CONSOLIDADAS)
    return _normalizar_df_consolidado(pd.DataFrame(filas))


def _leer_sheets_consolidado_seguro() -> tuple[pd.DataFrame, list[str]]:
    filas_sheets: list[dict] = []
    avisos: list[str] = []
    for pestana in PESTANAS_SHEETS:
        try:
            df_p = leer_pestana_sheets(pestana)
        except Exception as e:  # noqa: BLE001
            avisos.append(f"{pestana.strip()}: {e}")
            continue
        if df_p.empty:
            continue
        df_p.columns = [str(c).strip().lower() for c in df_p.columns]
        for _, fila in df_p.iterrows():
            tipo_reg = _a_texto(fila.get("tipo_registro")).lower()
            rut_val = _a_texto(fila.get("rut") or fila.get("rut_cliente"))
            nom_val = _a_texto(fila.get("nombre") or fila.get("nombre_cliente") or fila.get("nombre_proyecto"))
            if not tipo_reg:
                if nom_val and ("nombre_proyecto" in df_p.columns or _a_texto(fila.get("tipo_proyecto")) != ""):
                    tipo_reg = "proyecto"
                elif rut_val or nom_val:
                    tipo_reg = "cliente"
            if not tipo_reg and not rut_val and not nom_val:
                continue
            filas_sheets.append({
                "tipo_registro": tipo_reg or "registro",
                "id_registro": entero(fila.get("id_registro") or fila.get("id_cliente") or fila.get("id_proyecto")),
                "rut": parsear_rut_chileno(rut_val) or rut_val,
                "nombre": nom_val,
                "empresa": _a_texto(fila.get("empresa") or fila.get("nombre_empresa")),
                "correo": _a_texto(fila.get("correo") or fila.get("correo_cliente")),
                "telefono": _a_texto(fila.get("telefono") or fila.get("telefono_cliente")),
                "region": _a_texto(fila.get("region") or fila.get("region_cliente")),
                "comuna": _a_texto(fila.get("comuna") or fila.get("comuna_cliente")),
                "objetivo": _a_texto(fila.get("objetivo")),
                "tipo_proyecto": _a_texto(fila.get("tipo_proyecto")),
                "prioridad_proyecto": _a_texto(fila.get("prioridad_proyecto") or fila.get("prioridad")),
                "frecuencia": entero(fila.get("frecuencia")) or "",
                "urgencia": entero(fila.get("urgencia")) or "",
                "estado_proyecto": _a_texto(fila.get("estado_proyecto") or fila.get("estado")),
                "fecha_inicio": _a_texto(fila.get("fecha_inicio")),
                "fecha_termino_estimada": _a_texto(fila.get("fecha_termino_estimada") or fila.get("fecha_fin")),
                "hora_inicio": _a_texto(fila.get("hora_inicio")),
                "hora_fin": _a_texto(fila.get("hora_fin")),
                "presupuesto": _a_texto(fila.get("presupuesto")),
            })
    return _normalizar_df_consolidado(pd.DataFrame(filas_sheets) if filas_sheets else None), avisos


def unir_bd_y_planilla(df_bd: pd.DataFrame, df_sheets: pd.DataFrame) -> pd.DataFrame:
    bd_limpio = _normalizar_df_consolidado(df_bd)
    sheets_limpio = _normalizar_df_consolidado(df_sheets)
    if bd_limpio.empty and sheets_limpio.empty:
        return pd.DataFrame(columns=COLUMNAS_CONSOLIDADAS)

    combinado = pd.concat([bd_limpio, sheets_limpio], ignore_index=True)

    def _clave_fila(r: pd.Series) -> str:
        t = _a_texto(r.get("tipo_registro")).lower()
        rut_k = limpia_rut_cmp(r.get("rut"))
        nom_k = _a_texto(r.get("nombre")).lower()
        idr = entero(r.get("id_registro"))
        if t == "cliente" and rut_k:
            return f"cliente|rut:{rut_k}"
        if idr is not None:
            return f"{t}|id:{idr}"
        return f"{t}|nom:{nom_k}"

    combinado["_clave"] = combinado.apply(_clave_fila, axis=1)
    combinado["_no_nulos"] = combinado[COLUMNAS_CONSOLIDADAS].notna().sum(axis=1)
    combinado = combinado.sort_values(by="_no_nulos", ascending=False)
    combinado = combinado.drop_duplicates(subset=["_clave"], keep="first")
    combinado = combinado.drop(columns=["_clave", "_no_nulos"]).reset_index(drop=True)
    return combinado[COLUMNAS_CONSOLIDADAS].fillna("")


def construir_dataframe_planilla_completa() -> pd.DataFrame:
    df_bd = construir_dataframe_planilla_bd()
    df_sh, _ = _leer_sheets_consolidado_seguro()
    return unir_bd_y_planilla(df_bd, df_sh)


def planilla_completa_excel() -> bytes:
    df_todo = construir_dataframe_planilla_completa()
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df_todo.to_excel(w, index=False, sheet_name="Planilla_General")
        consulta("cliente").to_excel(w, index=False, sheet_name="Clientes")
        consulta("proyecto").to_excel(w, index=False, sheet_name="Proyectos")
        consulta("tutoria").to_excel(w, index=False, sheet_name="Tutorias")
        consulta("bloqueo_horario").to_excel(w, index=False, sheet_name="Bloqueos")
    return buf.getvalue()


def _buscar_id_cliente_por_rut(rut_valor, cache_rut: dict[str, int]) -> int | None:
    rut_key = limpia_rut_cmp(rut_valor)
    if not rut_key:
        return None
    if rut_key in cache_rut:
        return cache_rut[rut_key]

    try:
        filas = sb().table("cliente").select("id_cliente, rut").execute().data or []
        for r in filas:
            k_db = limpia_rut_cmp(r.get("rut"))
            idc_db = entero(r.get("id_cliente"))
            if k_db and idc_db is not None:
                cache_rut[k_db] = idc_db
    except Exception:  # noqa: BLE001
        pass

    return cache_rut.get(rut_key)


def _importar_dataframe_a_bd(df: pd.DataFrame, origen_nombre: str) -> tuple[int, list[str], list[int]]:
    if df is None or df.empty:
        return 0, [], []
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    df = df.replace(r"^\s*$", pd.NA, regex=True).dropna(how="all").fillna("")

    clientes_db = consulta("cliente")
    rut_a_id_cliente: dict[str, int] = {}
    tel_a_rut: dict[str, str] = {}
    for r in clientes_db.to_dict("records"):
        idc_db = entero(r.get("id_cliente"))
        rut_db = limpia_rut_cmp(r.get("rut"))
        if idc_db is not None and rut_db:
            rut_a_id_cliente[rut_db] = idc_db
        tel_clv = _clave_telefono(r.get("telefono_cliente"))
        if tel_clv and rut_db:
            tel_a_rut[tel_clv] = rut_db

    try:
        proys_db = sb().table("proyecto").select("id_proyecto, id_cliente, nombre_proyecto").execute().data or []
    except Exception:  # noqa: BLE001
        proys_db = consulta("proyecto").to_dict("records")
    proyectos_por_id: set[int] = set()
    proyectos_por_clave: dict[tuple[int | None, str], int] = {}
    for r in proys_db:
        idp_db = entero(r.get("id_proyecto"))
        if idp_db is None:
            continue
        proyectos_por_id.add(idp_db)
        clave_p = (entero(r.get("id_cliente")), _a_texto(r.get("nombre_proyecto")).lower())
        if clave_p[1] and clave_p not in proyectos_por_clave:
            proyectos_por_clave[clave_p] = idp_db

    procesados = 0
    errores: list[str] = []
    ids_agendar: list[int] = []
    ids_clientes_importados: list[int] = []

    for idx, fila in df.iterrows():
        tipo_reg = _a_texto(fila.get("tipo_registro")).lower()
        rut_col = _a_texto(fila.get("rut") or fila.get("rut_cliente"))
        nom_proy_col = _a_texto(fila.get("nombre_proyecto"))
        nom_cli_col = _a_texto(fila.get("nombre_cliente"))
        nom_col = _a_texto(fila.get("nombre"))
        tipo_proy_col = _a_texto(fila.get("tipo_proyecto"))

        # Ignora filas fantasma de Google Sheets Tables que solo tienen desplegables vacíos
        if not rut_col and not nom_col and not nom_proy_col and not nom_cli_col and not tipo_proy_col:
            continue

        es_proy = (
            tipo_reg == "proyecto"
            or (not tipo_reg and (nom_proy_col != "" or tipo_proy_col != ""))
        )
        es_cli = (
            not es_proy
            and (
                tipo_reg == "cliente"
                or (not tipo_reg and (rut_col != "" or nom_cli_col != "" or nom_col != ""))
            )
        )

        if not es_cli and not es_proy:
            continue

        if es_cli:
            nombre = _a_texto(nom_cli_col or nom_col)
            correo = _a_texto(fila.get("correo_cliente") or fila.get("correo"))
            empresa = _a_texto(fila.get("nombre_empresa") or fila.get("empresa")) or None
            tel_raw = _a_texto(fila.get("telefono_cliente") or fila.get("telefono"))
            tel = normalizar_telefono_cl(tel_raw) if tel_raw else None
            region = _a_texto(fila.get("region_cliente") or fila.get("region")) or None
            comuna = _a_texto(fila.get("comuna_cliente") or fila.get("comuna")) or None

            rut_formateado = parsear_rut_chileno(rut_col)
            if not rut_formateado or not nombre:
                errores.append(f"[{origen_nombre}] Fila {idx + 2}: RUT o nombre de cliente incompleto.")
                continue
            if correo and not valida_correo(correo):
                correo = None
            rut_cmp_cli = limpia_rut_cmp(rut_formateado)
            if tel:
                tel_clv = _clave_telefono(tel)
                dueno_tel = tel_a_rut.get(tel_clv)
                if dueno_tel and dueno_tel != rut_cmp_cli:
                    errores.append(
                        f"[{origen_nombre}] Fila {idx + 2}: el teléfono {tel} ya está asignado a otro cliente."
                    )
                    continue
                for k_old, r_old in list(tel_a_rut.items()):
                    if r_old == rut_cmp_cli and k_old != tel_clv:
                        tel_a_rut.pop(k_old, None)
                tel_a_rut[tel_clv] = rut_cmp_cli
            if comuna and region and comuna not in COMUNAS_POR_REGION.get(region, []):
                comuna = None

            try:
                res_cli = sb().table("cliente").upsert({
                    "rut": rut_formateado,
                    "nombre_cliente": nombre,
                    "nombre_empresa": empresa,
                    "correo_cliente": correo or "sin-correo@analiticasoluciones.cl",
                    "telefono_cliente": tel,
                    "region_cliente": region,
                    "comuna_cliente": comuna,
                }, on_conflict="rut").execute()
                idc_guardado = entero(((res_cli.data or [{}])[0]).get("id_cliente")) or _buscar_id_cliente_por_rut(rut_formateado, {})
                if idc_guardado is not None:
                    rut_a_id_cliente[rut_cmp_cli] = idc_guardado
                    ids_clientes_importados.append(idc_guardado)
                procesados += 1
            except Exception as e:  # noqa: BLE001
                errores.append(f"[{origen_nombre}] Fila {idx + 2}: no se pudo guardar cliente ({e}).")

        elif es_proy:
            nom = (nom_proy_col or nom_col).strip()
            obj = _a_texto(fila.get("objetivo")) or nom
            tipo = tipo_proy_col or TIPOS_PROYECTO[0]
            prio = _a_texto(fila.get("prioridad_proyecto") or fila.get("prioridad")) or "Media"
            freq_val = entero(fila.get("frecuencia")) or 2
            urg_val = entero(fila.get("urgencia")) or 3
            fact_val = entero(fila.get("factibilidad") or fila.get("facilidada"))
            est = norm_estado(fila.get("estado_proyecto") or fila.get("estado") or ESTADO_POR_INICIAR)
            fini_raw = _a_texto(fila.get("fecha_inicio"))
            fini_dt = pd.to_datetime(fini_raw, dayfirst=True, errors="coerce") if fini_raw else pd.Timestamp(hoy_agenda())
            if pd.isna(fini_dt):
                fini_dt = pd.Timestamp(hoy_agenda())

            if not nom:
                errores.append(f"[{origen_nombre}] Fila {idx + 2}: nombre de proyecto vacío.")
                continue

            rut_proy_raw = _a_texto(fila.get("rut_cliente") or fila.get("rut"))
            idc_proy = _buscar_id_cliente_por_rut(rut_proy_raw, rut_a_id_cliente)

            fterm_raw = _a_texto(fila.get("fecha_termino_estimada") or fila.get("fecha_fin"))
            fterm_dt = pd.to_datetime(fterm_raw, dayfirst=True, errors="coerce") if fterm_raw else pd.NaT
            pres_raw = _a_texto(fila.get("presupuesto"))
            pres_val, _ = parsear_presupuesto(pres_raw) if pres_raw else (None, None)

            payload = {
                "id_cliente": idc_proy,
                "id_proyecto_origen": entero(fila.get("id_proyecto_origen")),
                "nombre_proyecto": nom,
                "objetivo": obj or nom,
                "tipo_proyecto": tipo,
                "prioridad_proyecto": prio if prio in PRIORIDADES else "Media",
                "frecuencia": min(max(freq_val, 1), 5),
                "impacto": entero(fila.get("impacto")),
                "urgencia": min(max(urg_val, 1), 5),
                "factibilidad": fact_val,
                "estado_proyecto": est,
                "fecha_inicio": fini_dt.date().isoformat(),
                "fecha_termino_estimada": fterm_dt.date().isoformat() if not pd.isna(fterm_dt) else None,
                "presupuesto": pres_val,
            }
            try:
                idp_raw = _a_texto(fila.get("id_registro") or fila.get("id_proyecto"))
                m_cod = re.fullmatch(r"(?:PRJ|NX)-(\d+)", idp_raw.upper()) if idp_raw else None
                idp_sheet = int(m_cod.group(1)) if m_cod else entero(idp_raw)
                clave_proy = (idc_proy, nom.lower())
                idp_destino = None
                if idp_sheet is not None and idp_sheet in proyectos_por_id:
                    idp_destino = idp_sheet
                elif clave_proy in proyectos_por_clave:
                    idp_destino = proyectos_por_clave[clave_proy]

                if idp_destino is not None:
                    res_up = sb().table("proyecto").update(payload).eq("id_proyecto", idp_destino).execute()
                    idp_saved = entero(((res_up.data or [{}])[0]).get("id_proyecto")) or idp_destino
                elif idp_sheet is not None:
                    res_up = sb().table("proyecto").upsert({**payload, "id_proyecto": idp_sheet}, on_conflict="id_proyecto").execute()
                    idp_saved = entero(((res_up.data or [{}])[0]).get("id_proyecto")) or idp_sheet
                else:
                    res_up = sb().table("proyecto").insert(payload).execute()
                    idp_saved = entero(((res_up.data or [{}])[0]).get("id_proyecto"))
                if idp_saved is not None:
                    proyectos_por_id.add(idp_saved)
                    proyectos_por_clave[clave_proy] = idp_saved
                    if est == ESTADO_TERMINADO:
                        limpiar_sesiones_proyecto_finalizado(idp_saved)
                    else:
                        ids_agendar.append(idp_saved)
                procesados += 1
            except Exception as e:  # noqa: BLE001
                errores.append(f"[{origen_nombre}] Fila {idx + 2}: no se pudo guardar proyecto ({e}).")

    for idc_imp in sorted(set(ids_clientes_importados)):
        ids_agendar.extend(_proyectos_pendientes_sin_sesiones(idc_imp))

    return procesados, errores, sorted(set(ids_agendar))


def _proyectos_pendientes_sin_sesiones(id_cliente: int | None = None) -> list[int]:
    hoy = hoy_agenda()
    try:
        proys = (
            _leer("proyecto", "id_cliente", [id_cliente])
            if id_cliente is not None
            else _leer("proyecto")
        )
    except Exception:  # noqa: BLE001
        proys = consulta("proyecto").to_dict("records")

    candidatos: list[int] = []
    for p in proys:
        idp = entero(p.get("id_proyecto"))
        if idp is None:
            continue
        if id_cliente is not None and entero(p.get("id_cliente")) != id_cliente:
            continue
        raw_est = _a_texto(p.get("estado_proyecto")).lower()
        if raw_est == "cancelado" or norm_estado(raw_est) == ESTADO_TERMINADO:
            continue
        if _fecha_ag(p.get("fecha_termino_estimada")) is None:
            continue
        candidatos.append(idp)

    if not candidatos:
        return []

    try:
        sesiones = _leer("sesion_programada", "id_proyecto", candidatos)
    except Exception:  # noqa: BLE001
        sesiones = []
    con_sesion: set[int] = set()
    for s in sesiones:
        if (_a_texto(s.get("estado_sesion")) or "programada").lower() != "programada":
            continue
        f_s = _fecha_ag(s.get("fecha_sesion"))
        idp_s = entero(s.get("id_proyecto"))
        if idp_s is not None and f_s is not None and f_s >= hoy:
            con_sesion.add(idp_s)
    return [idp for idp in candidatos if idp not in con_sesion]


def sincronizar_planilla_general_sheets():
    """Sincroniza bidireccionalmente Google Sheets <-> Supabase limpiando caché."""
    ss.pop("_cache", None)
    ss.pop("_errores_db", None)
    invalidar()

    procesados_total = 0
    errores_total: list[str] = []
    avisos_sheets: list[str] = []
    ids_agendar_total: list[int] = []
    pestanas_leidas = 0

    for pestana in PESTANAS_SHEETS:
        try:
            df_p = leer_pestana_sheets(pestana)
            pestanas_leidas += 1
        except Exception as e:  # noqa: BLE001
            errores_total.append(f"[{pestana.strip()}] Lectura omitida: {e}")
            continue
        if df_p.empty:
            continue
        p_cnt, p_err, p_ids = _importar_dataframe_a_bd(df_p, pestana.strip())
        procesados_total += p_cnt
        errores_total.extend(p_err)
        ids_agendar_total.extend(p_ids)

    res_agenda_sync = agendar_proyectos(sorted(set(ids_agendar_total))) if ids_agendar_total else None

    ss.pop("_cache", None)
    invalidar()

    # Exporta a Google Sheets los registros de la BD que aún no figuren en la hoja (solo si hay escritura configurada)
    exportados_sheets = 0
    if _sheets_escritura_configurada():
        df_bd_actual = construir_dataframe_planilla_bd()
        df_sh_actual, _ = _leer_sheets_consolidado_seguro()
        claves_sh = set()
        if not df_sh_actual.empty:
            for _, r in df_sh_actual.iterrows():
                claves_sh.add(_clave_sync(r.to_dict()))

        for _, r in df_bd_actual.iterrows():
            fila_dict = r.to_dict()
            if _clave_sync(fila_dict) not in claves_sh:
                ok_e, msg_e = anexar_fila_google_sheets(PLANILLA_GENERAL_SHEET, fila_dict)
                if ok_e:
                    exportados_sheets += 1
                elif msg_e and "webhook" not in msg_e.lower() and "credencial" not in msg_e.lower() and "secrets" not in msg_e.lower():
                    avisos_sheets.append(str(msg_e))

    registrar_carga_log(
        nombre_archivo="sincronizacion_bidireccional_sheets",
        tipo_plantilla="General",
        estado_carga="completada" if not errores_total else ("parcial" if procesados_total > 0 else "aviso"),
        filas_total=procesados_total + exportados_sheets + len(errores_total),
        errores=[str(x) for x in (errores_total + avisos_sheets)],
    )

    ss.pop("_cache", None)
    invalidar()
    msg_partes = []
    if procesados_total > 0:
        msg_partes.append(f"{procesados_total} registro(s) cargados/actualizados en la base de datos")
    if exportados_sheets > 0:
        msg_partes.append(f"{exportados_sheets} registro(s) enviados a Google Sheets")
    if res_agenda_sync and res_agenda_sync[1]:
        msg_partes.append(res_agenda_sync[1])

    if msg_partes:
        st.success("Sincronización completa: " + " · ".join(msg_partes) + ".")
    elif pestanas_leidas == 0:
        st.info("No se pudo leer la hoja externa en este momento; se mantiene toda la información consolidada de la base de datos.")
    else:
        st.info("La base de datos y la planilla ya están alineadas con todos los registros disponibles.")

    if avisos_sheets:
        avisos_unicos = list(dict.fromkeys(str(x).strip() for x in avisos_sheets if x is not None and str(x).strip()))
        if avisos_unicos:
            st.warning("Detalle Google Sheets: " + " | ".join(avisos_unicos[:3]))

    if errores_total:
        errores_limpios = [str(x).strip() for x in errores_total if x is not None and str(x).strip()]
        st.caption("Algunas filas fueron omitidas por formato incompleto sin interrumpir el proceso: " + " | ".join(errores_limpios[:5]))


def pg_planillas():
    encabezado(
        "Cargar planillas",
        "Sincroniza planilla y base de datos en ambos sentidos y descarga todo consolidado.",
    )
    with st.container(key="panel_planillas"):
        panel_cab(
            "Sincronización y carga de planillas",
            "Lo cargado en planilla pasa a la base de datos y la descarga incluye todo lo de la base de datos y la planilla.",
        )

        archivo_subido = st.file_uploader(
            "Subir planilla (.xlsx o .csv) para cargar a la base de datos",
            type=["xlsx", "csv"],
            key="uploader_planilla_general",
        )
        if archivo_subido is not None:
            try:
                if archivo_subido.name.lower().endswith(".csv"):
                    df_up = pd.read_csv(archivo_subido, dtype=str)
                else:
                    df_up = pd.read_excel(archivo_subido, dtype=str)
                cnt_up, err_up, ids_up = _importar_dataframe_a_bd(df_up, archivo_subido.name)
                res_agenda_up = agendar_proyectos(sorted(set(ids_up))) if ids_up else None
                ss.pop("_cache", None)
                invalidar()
                st.success(f"Archivo «{archivo_subido.name}» procesado: {cnt_up} registro(s) guardados en la base de datos.")
                if res_agenda_up and res_agenda_up[1]:
                    st.info(res_agenda_up[1])
                if err_up:
                    st.caption("Observaciones: " + " | ".join(err_up[:5]))
            except Exception as e:  # noqa: BLE001
                st.warning(f"No se pudo leer el archivo subido ({e}), pero la aplicación continúa operativa.")

        c1, c2 = st.columns(2)
        with c1:
            if st.button(
                "Sincronizar planilla y BD",
                type="primary",
                icon=":material/sync:",
                key="btn_sync_sheets_general",
                use_container_width=True,
            ):
                sincronizar_planilla_general_sheets()
        with c2:
            st.download_button(
                "Descargar planilla completa",
                planilla_completa_excel(),
                file_name=f"planilla_completa_{hoy_agenda():%Y%m%d}.xlsx",
                icon=":material/download:",
                key="btn_descargar_planilla_general",
                use_container_width=True,
            )

        df_preview = construir_dataframe_planilla_completa()
        st.caption(f"{len(df_preview)} registro(s) consolidados (BD + Planilla) en {len(df_preview.columns)} columnas.")
        if not df_preview.empty:
            st.dataframe(df_preview, use_container_width=True, hide_index=True)
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Proyectos + Etapas visuales (7 en una sola fila)
# ══════════════════════════════════════════════════════════════════════
def limpiar_filtros(prefijo: str):
    for k in [k for k in ss.keys() if k.startswith(prefijo)]:
        ss.pop(k, None)


def toggle_etapa_proyecto(id_proy: int, orden_etapa: int, ya_completada: bool):
    etapas_id, por_nom = mapa_etapas()
    hoy = hoy_agenda()
    try:
        if ya_completada:
            ids_a_borrar = []
            for ord_i, nom_et in ETAPAS_PROYECTO:
                if ord_i >= orden_etapa:
                    ide = por_nom.get(nom_et.lower()) or ord_i
                    ids_a_borrar.append(ide)
            if ids_a_borrar:
                sb().table("proyecto_etapa").delete().eq("id_proyecto", id_proy).in_("id_etapa", ids_a_borrar).execute()
            restantes = (
                sb().table("proyecto_etapa")
                .select("id_proyecto_etapa, id_etapa, fecha_etapa")
                .eq("id_proyecto", id_proy)
                .execute()
                .data
                or []
            )
            ord_rows = []
            for r in restantes:
                ide_r = entero(r.get("id_etapa"))
                ord_r = etapas_id.get(ide_r, (f"Etapa {ide_r}", ide_r or 1))[1]
                ord_rows.append((ord_r, entero(r.get("id_proyecto_etapa")), _fecha_ag(r.get("fecha_etapa"))))
            ord_rows.sort(key=lambda x: x[0])
            prev_f: date | None = None
            for _, id_pe, f_r in ord_rows:
                if f_r is None:
                    continue
                f_adj = min(f_r, hoy)
                if prev_f is not None and f_adj < prev_f:
                    f_adj = prev_f
                prev_f = f_adj
                if id_pe is not None and f_adj != f_r:
                    sb().table("proyecto_etapa").update({"fecha_etapa": f_adj.isoformat()}).eq("id_proyecto_etapa", id_pe).execute()
            nuevo_max = max((x[0] for x in ord_rows), default=0)
        else:
            existentes = (
                sb().table("proyecto_etapa")
                .select("id_proyecto_etapa, id_etapa, fecha_etapa")
                .eq("id_proyecto", id_proy)
                .execute()
                .data
                or []
            )
            por_id_ex: dict[int, tuple[int | None, date | None]] = {}
            for x in existentes:
                ide_x = entero(x.get("id_etapa"))
                if ide_x is not None:
                    por_id_ex[ide_x] = (entero(x.get("id_proyecto_etapa")), _fecha_ag(x.get("fecha_etapa")))

            nuevas = []
            prev_f = None
            max_ord_total = orden_etapa
            for ord_i, nom_et in ETAPAS_PROYECTO:
                ide = por_nom.get(nom_et.lower()) or ord_i
                if ide in por_id_ex:
                    max_ord_total = max(max_ord_total, ord_i)
                    id_pe, f_ex = por_id_ex[ide]
                    if f_ex is not None:
                        f_adj = min(f_ex, hoy)
                        if prev_f is not None and f_adj < prev_f:
                            f_adj = prev_f
                        prev_f = f_adj
                        if id_pe is not None and f_adj != f_ex:
                            sb().table("proyecto_etapa").update({"fecha_etapa": f_adj.isoformat()}).eq("id_proyecto_etapa", id_pe).execute()
                elif ord_i <= orden_etapa:
                    f_nueva = hoy if prev_f is None else min(hoy, max(hoy, prev_f))
                    prev_f = f_nueva
                    nuevas.append({
                        "id_proyecto": id_proy,
                        "id_etapa": ide,
                        "fecha_etapa": f_nueva.isoformat(),
                    })
            if nuevas:
                sb().table("proyecto_etapa").insert(nuevas).execute()
            nuevo_max = max_ord_total

        sincronizar_estado_por_etapas(id_proy, nuevo_max)
        invalidar()
    except Exception as e:  # noqa: BLE001
        st.error(f"No se pudo actualizar la etapa: {e}")


def limpiar_proyectos_duplicados() -> tuple[str, str]:
    try:
        proys = _leer("proyecto", orden="id_proyecto")
        grupos: dict[tuple[int | None, str], list[dict]] = {}
        for r in proys:
            idp = entero(r.get("id_proyecto"))
            nom = _a_texto(r.get("nombre_proyecto")).lower()
            if idp is None or not nom:
                continue
            clave = (entero(r.get("id_cliente")), nom)
            grupos.setdefault(clave, []).append(r)

        eliminados = 0
        ids_validos_reagendar: list[int] = []
        for grupo in grupos.values():
            if len(grupo) <= 1:
                continue
            grupo.sort(key=lambda x: entero(x.get("id_proyecto")) or 0)
            original = grupo[0]
            id_orig = entero(original.get("id_proyecto"))
            if id_orig is None:
                continue
            ids_dup = [entero(d.get("id_proyecto")) for d in grupo[1:] if entero(d.get("id_proyecto")) is not None]
            if not ids_dup:
                continue

            try:
                sb().table("proyecto").update({"id_proyecto_origen": id_orig}).in_("id_proyecto_origen", ids_dup).execute()
            except Exception:  # noqa: BLE001
                pass
            try:
                sb().table("mensaje_contacto").update({"id_proyecto": id_orig}).in_("id_proyecto", ids_dup).execute()
            except Exception:  # noqa: BLE001
                pass
            sb().table("sesion_programada").delete().in_("id_proyecto", ids_dup).execute()
            sb().table("proyecto_etapa").delete().in_("id_proyecto", ids_dup).execute()
            sb().table("proyecto").delete().in_("id_proyecto", ids_dup).execute()
            eliminados += len(ids_dup)

            est_orig = norm_estado(original.get("estado_proyecto"))
            if est_orig != ESTADO_TERMINADO and _a_texto(original.get("estado_proyecto")).lower() != "cancelado":
                ids_validos_reagendar.append(id_orig)

        if eliminados == 0:
            return "base", "No se encontraron proyectos duplicados para limpiar."

        if ids_validos_reagendar:
            agendar_proyectos(sorted(set(ids_validos_reagendar)))
        invalidar()
        return (
            "ok",
            f"Limpieza completada: se eliminaron {eliminados} proyecto(s) duplicado(s) y se reagendaron los registros originales.",
        )
    except Exception as e:  # noqa: BLE001
        return "error", f"No se pudieron limpiar los proyectos duplicados: {e}"


def tarjeta_proyecto_etapas(r: dict, pe: pd.DataFrame, etapas_id: dict):
    idp = entero(r["id_proyecto"])
    et_act, av_calc, hist_et = avance_por_etapa(idp, r["estado"], pe, etapas_id)

    fechas_por_orden: dict[int, str] = {}
    for hr in hist_et.to_dict("records"):
        ord_i = entero(hr.get("orden"))
        if ord_i is not None:
            fechas_por_orden[ord_i] = fecha_corta_txt(hr.get("fecha_etapa"))

    completadas = set(fechas_por_orden.keys())
    if r["estado"] == ESTADO_TERMINADO:
        completadas = {x[0] for x in ETAPAS_PROYECTO}
    max_comp = max(completadas) if completadas else 0
    siguiente_orden = max_comp + 1 if max_comp < len(ETAPAS_PROYECTO) else None

    pendientes_noms = [nom for ord_i, nom in ETAPAS_PROYECTO if ord_i not in completadas]
    prio_txt = f"Prioridad {(_a_texto(r.get('prioridad_proyecto')) or 'media').lower()}"
    if siguiente_orden and siguiente_orden <= len(ETAPAS_PROYECTO):
        curr_nom = dict(ETAPAS_PROYECTO)[siguiente_orden]
        resto = [nom for ord_i, nom in ETAPAS_PROYECTO if ord_i > siguiente_orden]
        if len(resto) > 1:
            pend_str = f"{', '.join(resto[:-1])} y {resto[-1]} pendientes."
        elif len(resto) == 1:
            pend_str = f"{resto[0]} pendiente."
        else:
            pend_str = "Última etapa en curso."
        subtitulo = f"{prio_txt} · {curr_nom} en curso · {pend_str}"
    elif not pendientes_noms:
        subtitulo = f"{prio_txt} · Todas las etapas completadas."
    else:
        subtitulo = f"{prio_txt} · {et_act}"

    cod = codigo_proyecto(idp)
    pres_base = float(r["presupuesto_n"] or 0.0)
    pres_txt = clp(pres_base) if pres_base else "$0"
    rec_val = float(r.get("presupuesto_reconocido") or 0.0)
    pct_rec = float(r.get("pct_reconocido") or 0.0)
    rec_txt = f" · Reconocido por etapas: {clp(rec_val)} ({pct_rec:.0f} %)" if pres_base > 0 else ""
    f_entrega = fecha_corta_txt(r.get("fecha_termino_estimada") or r.get("fecha_termino_real"))
    et_header = dict(ETAPAS_PROYECTO).get(siguiente_orden, et_act)

    with st.container(key=f"panel_proy_card_{idp}"):
        md(
            f'<div class="proy-card-head">'
            f'<div><span class="proy-code">{esc(cod)}</span><span class="proy-title">{esc(r["nombre_proyecto"])}</span>'
            f'<div class="proy-sub">{esc(subtitulo)}</div></div>'
            f'<div>{badge_estado(r["estado"])}</div></div>'
        )
        md(
            f'<div class="proy-meta">'
            f'<div><div class="ml">Cliente</div><div class="mv">{esc(r["cliente"])}</div></div>'
            f'<div><div class="ml">Tipo cliente</div><div class="mv">{esc(r["tipo_cli"])}</div></div>'
            f'<div><div class="ml">Fecha de entrega</div><div class="mv">{esc(f_entrega)}</div></div>'
            f'<div><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">'
            f'<span class="ml" style="margin:0">Avance del proyecto</span>'
            f'<span class="mv">{av_calc:.0f} %</span></div>'
            f'<div class="barra"><i style="width:{av_calc:.0f}%"></i></div></div>'
            f'</div>'
        )
        md(
            f'<div class="proy-pres-box"><div class="pl">Presupuesto base</div>'
            f'<div class="pv">{esc(pres_txt)}<span style="font-size:13px;font-weight:500;color:#5b6472">{esc(rec_txt)}</span></div></div>'
        )
        md(
            f'<div class="etapas-bar">'
            f'<b>Etapa actual: {esc(et_header)}</b>'
            f'<span>{len(completadas)} de {len(ETAPAS_PROYECTO)} etapas completadas</span></div>'
        )

        with st.container(key=f"etapas_fila_{idp}"):
            cols = st.columns(len(ETAPAS_PROYECTO), gap="small")
            for col, (ord_i, nom_et) in zip(cols, ETAPAS_PROYECTO):
                done = ord_i in completadas
                is_curr = (ord_i == siguiente_orden)
                tile_cls = "etapa-tile actual" if is_curr else "etapa-tile"
                chk_cls = "et-chk done" if done else ("et-chk curr" if is_curr else "et-chk pend")
                chk_txt = "✓" if done else ""
                sub_txt = (
                    fechas_por_orden.get(ord_i, "Completada")
                    if done else ("En curso" if is_curr else "Pendiente")
                )
                with col:
                    md(
                        f'<div class="{tile_cls}">'
                        f'<div class="et-top"><span class="{chk_cls}">{chk_txt}</span><span>{esc(nom_et)}</span></div>'
                        f'<div class="et-sub">{esc(sub_txt)}</div></div>'
                    )
                    if idp is not None:
                        lbl_btn = "Desmarcar" if done else "Completar"
                        st.button(
                            lbl_btn,
                            key=f"btn_et_{idp}_{ord_i}",
                            type="primary" if is_curr else "secondary",
                            use_container_width=True,
                            on_click=toggle_etapa_proyecto,
                            args=(idp, ord_i, done),
                        )


def pg_proyectos():
    p = proyectos_df()
    n = {e: int((p["estado"] == e).sum()) for e in ESTADOS_FORM}
    encabezado("Proyectos", "Consulta, filtra por estado y actualiza las etapas de cada proyecto.")

    if ss.get("proy_dup_msg"):
        tipo_d, txt_d = ss.pop("proy_dup_msg")
        banner("Proyectos", txt_d, tipo_d)

    opciones_tab = ["Todos", ESTADO_EN_CURSO, ESTADO_TERMINADO, ESTADO_POR_INICIAR]
    etiquetas_tab = {"Todos": f"Todos ({len(p)})"} | {e: f"{ETIQUETA_ESTADO[e]} ({n[e]})" for e in ESTADOS_FORM}
    sel_estado_tab = tabs("proy_estado_tab", opciones_tab, etiquetas_tab)

    with st.container(key="panel_filtros_proy"):
        a, b, c = st.columns([2.6, 1.2, 1.2])
        q = a.text_input("Buscar", key="fp_q", placeholder="Buscar por proyecto o cliente")
        tip = b.selectbox("Tipo de proyecto", sorted(p["tipo_proyecto"].dropna().unique()) or TIPOS_PROYECTO,
                          key="fp_tipo", index=None, placeholder="Todos")
        pri = c.selectbox("Prioridad", PRIORIDADES, key="fp_prioridad", index=None, placeholder="Todas")
        fb1, fb2, _ = st.columns([1.2, 1.6, 4.2])
        fb1.button("Limpiar filtros", key="fp_limpiar", on_click=limpiar_filtros, args=("fp_",), use_container_width=True)
        if fb2.button("Limpiar duplicados", key="fp_limpiar_dups", icon=":material/cleaning_services:", use_container_width=True):
            ss["proy_dup_msg"] = limpiar_proyectos_duplicados()
            st.rerun()

    v = p
    if sel_estado_tab != "Todos":
        v = v[v["estado"] == sel_estado_tab]
    if q:
        patron = q.strip().lower()
        v = v[v["nombre_proyecto"].fillna("").str.lower().str.contains(patron, regex=False)
              | v["cliente"].fillna("").str.lower().str.contains(patron, regex=False)]
    if tip:
        v = v[v["tipo_proyecto"] == tip]
    if pri:
        v = v[v["prioridad_proyecto"].fillna("").str.lower() == pri.lower()]
    v = v.sort_values("fecha_inicio", ascending=False, na_position="last")

    with st.expander(f"Listado de proyectos ({len(v)} de {len(p)})", expanded=False):
        lista_proyectos(v)

    pe = consulta("proyecto_etapa")
    etapas_id, _ = mapa_etapas()
    st.markdown('<div class="sec-t">Etapas y seguimiento por proyecto</div>', unsafe_allow_html=True)
    if v.empty:
        md('<div class="ctx">No hay proyectos en este estado.</div>')
    else:
        for r in v.head(30).to_dict("records"):
            tarjeta_proyecto_etapas(r, pe, etapas_id)
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Clientes
# ══════════════════════════════════════════════════════════════════════
def al_cambiar_region():
    ss["nc_comuna"] = None


def registrar_cliente():
    s = ss
    campos_malos: list[str] = []
    err: dict[str, str] = {}
    rut_formateado = parsear_rut_chileno(s.get("nc_rut"))

    if not (s.get("nc_nombre") or "").strip():
        err["nc_nombre"] = "Ingresa el nombre del cliente."
        campos_malos.append("Nombre del cliente")
    if not rut_formateado:
        err["nc_rut"] = "Ingresa un RUT válido (Ej: 12.345.678-9 o 123456789)."
        campos_malos.append("RUT")

    if not valida_correo(s.get("nc_correo", "")):
        err["nc_correo"] = "Ingresa un correo electrónico válido."
        campos_malos.append("Correo electrónico")
    tel_norm = None
    tel_raw = (s.get("nc_tel") or "").strip()
    if tel_raw:
        tel_norm = normalizar_telefono_cl(tel_raw)
        if not tel_norm:
            err["nc_tel"] = "Ingresa un teléfono chileno válido (Ej: +56 9 1234 5678)."
            campos_malos.append("Teléfono")
        elif telefono_asignado_a_otro_cliente(tel_norm):
            err["nc_tel"] = "Este teléfono ya está asignado a otro cliente."
            campos_malos.append("Teléfono")

    s["errores"] = err
    if err:
        s["resultado_cli"] = ("error", f"Revisa los siguientes campos: {', '.join(campos_malos)}.")
        return

    payload = {
        "rut": rut_formateado,
        "nombre_cliente": s["nc_nombre"].strip(),
        "nombre_empresa": (s.get("nc_empresa") or "").strip() or None,
        "correo_cliente": s["nc_correo"].strip(),
        "telefono_cliente": tel_norm,
        "region_cliente": s.get("nc_region"),
        "comuna_cliente": s.get("nc_comuna"),
    }
    try:
        res_ins = sb().table("cliente").insert(payload).execute()
        idc_nuevo = entero(((res_ins.data or [{}])[0]).get("id_cliente"))

        res_agenda_cli = None
        if idc_nuevo is not None:
            ids_asoc = [entero(x) for x in (s.get("nc_proyectos_asoc") or []) if entero(x) is not None]
            if ids_asoc:
                sb().table("proyecto").update({"id_cliente": idc_nuevo}).in_("id_proyecto", ids_asoc).execute()
            ids_pend = _proyectos_pendientes_sin_sesiones(idc_nuevo)
            ids_agendar_cli = sorted(set(ids_asoc + ids_pend))
            if ids_agendar_cli:
                res_agenda_cli = agendar_proyectos(ids_agendar_cli)

        fila_sheet = {
            **payload,
            "tipo_registro": "cliente",
            "id_registro": idc_nuevo or "",
            "nombre": payload["nombre_cliente"],
            "empresa": payload["nombre_empresa"] or "",
            "correo": payload["correo_cliente"],
            "telefono": payload["telefono_cliente"] or "",
            "region": payload["region_cliente"] or "",
            "comuna": payload["comuna_cliente"] or "",
        }
        guardar_en_planilla_automatico("planilla", fila_sheet)
        if _sheets_escritura_configurada():
            anexar_fila_google_sheets("clientes", fila_sheet)

        invalidar()
        for k in ("nc_nombre", "nc_rut", "nc_correo", "nc_tel", "nc_empresa"):
            s[k] = ""
        s["nc_region"] = None
        s["nc_comuna"] = None
        s["nc_proyectos_asoc"] = []
        msg_ok_cli = "Registro exitoso."
        if res_agenda_cli and res_agenda_cli[1]:
            msg_ok_cli = f"{msg_ok_cli} {res_agenda_cli[1]}"
        s["resultado_cli"] = ("ok" if (not res_agenda_cli or res_agenda_cli[0] == "ok") else "aviso", msg_ok_cli)
    except Exception as e:  # noqa: BLE001
        det = str(e).lower()
        if "rut" in det:
            campo_err = "RUT"
        elif "correo" in det:
            campo_err = "Correo electrónico"
        elif "telefono" in det:
            campo_err = "Teléfono"
        elif "nombre" in det:
            campo_err = "Nombre del cliente"
        else:
            campo_err = f"datos del cliente ({e})"
        s["resultado_cli"] = ("error", f"Error en el campo: {campo_err}.")


def lista_clientes_html(df: pd.DataFrame, conteo: dict):
    if df.empty:
        md('<div class="ctx" style="padding:24px 0;text-align:center">No hay clientes para mostrar.</div>')
        return
    h = (
        '<div class="lista"><div class="fila cab cols-cli"><div>RUT</div><div>Cliente</div><div>Perfil</div>'
        '<div>Contacto</div><div>Ubicación</div><div>Proyectos</div></div>'
    )
    for r in df.to_dict("records"):
        idc = entero(r["id_cliente"])
        rut_txt = limpio(r.get("rut")) or (str(idc) if idc is not None else "—")
        emp_nom = limpio(r.get("nombre_empresa"))
        emp = bool(emp_nom)
        nombre = emp_nom or limpio(r.get("nombre_cliente")) or "—"
        sub = f'Contacto: {esc(limpio(r.get("nombre_cliente")))}' if emp and limpio(r.get("nombre_cliente")) else ""
        ubic = ", ".join(x for x in (limpio(r.get("comuna_cliente")), limpio(r.get("region_cliente"))) if x) or "—"
        h += (
            f'<div class="fila cols-cli"><div><b>{esc(rut_txt)}</b></div>'
            f'<div><div class="nom">{esc(nombre)}</div><div class="sub">{sub}</div></div>'
            f'<div>{badge_tipo_cliente("Empresa" if emp else "Particular")}</div>'
            f'<div>{esc(limpio(r.get("correo_cliente")) or "—")}<div class="sub">{esc(limpio(r.get("telefono_cliente")) or "")}</div></div>'
            f'<div>{esc(ubic)}</div><div>{conteo.get(idc, 0)}</div></div>'
        )
    md(h + "</div>")


def pg_clientes():
    c = consulta("cliente")
    p = consulta("proyecto")
    conteo = p["id_cliente"].map(entero).dropna().value_counts().to_dict()
    encabezado("Clientes", "Consulta a tus clientes y registra nuevos accesos al portal.")

    r = ss.get("resultado_cli")
    if r:
        banner("Registro de cliente", r[1], "ok" if r[0] == "ok" else ("base" if r[0] == "aviso" else "error"))

    ids_sin_sesion = set(_proyectos_pendientes_sin_sesiones())
    opts_proy_pend: dict[int, str] = {}
    for pr in p.to_dict("records"):
        idp_p = entero(pr.get("id_proyecto"))
        if idp_p is None:
            continue
        est_p = _a_texto(pr.get("estado_proyecto")).lower()
        if est_p == "cancelado" or norm_estado(est_p) == ESTADO_TERMINADO:
            continue
        idc_p = entero(pr.get("id_cliente"))
        if idc_p is None or idp_p in ids_sin_sesion:
            nom_p = limpio(pr.get("nombre_proyecto")) or f"Proyecto {idp_p}"
            etq_extra = "Sin cliente" if idc_p is None else "Sin bloques"
            opts_proy_pend[idp_p] = f"{codigo_proyecto(idp_p)} · {nom_p} ({etq_extra})"

    if "nc_proyectos_asoc" in ss:
        ss["nc_proyectos_asoc"] = [x for x in (ss["nc_proyectos_asoc"] or []) if x in opts_proy_pend]

    with st.expander("Registrar cliente", expanded=bool(ss.get("errores"))):
        err = ss.get("errores", {})
        st.markdown(css_errores(err), unsafe_allow_html=True)
        a, b = st.columns([2, 1.4])
        with a:
            st.text_input("Nombre del cliente *", key="nc_nombre", placeholder="Nombre y apellido")
            mensaje_error("nc_nombre")
        with b:
            st.text_input(
                "RUT *",
                key="nc_rut",
                placeholder="Ej: 12.345.678-9",
            )
            mensaje_error("nc_rut")
        a, b = st.columns(2)
        with a:
            st.text_input("Correo electrónico *", key="nc_correo", placeholder="correo@ejemplo.cl")
            mensaje_error("nc_correo")
        with b:
            st.text_input("Teléfono", key="nc_tel", placeholder="+56 9 1234 5678")
            mensaje_error("nc_tel")

        st.text_input("Nombre de la empresa (opcional)", key="nc_empresa", placeholder="Nombre de la empresa")

        reg_col, com_col = st.columns(2)
        with reg_col:
            reg_sel = st.selectbox(
                "Región", REGIONES, key="nc_region", index=None,
                placeholder="Selecciona primero una región", on_change=al_cambiar_region,
            )
        with com_col:
            comunas_disp = COMUNAS_POR_REGION.get(reg_sel, []) if reg_sel else []
            st.selectbox(
                "Comuna", comunas_disp, key="nc_comuna", index=None,
                placeholder="Selecciona una comuna" if reg_sel else "Selecciona una región primero",
                disabled=not bool(reg_sel),
            )
        st.multiselect(
            "Asociar proyectos pendientes y agendar bloques (opcional)",
            options=list(opts_proy_pend.keys()),
            key="nc_proyectos_asoc",
            format_func=lambda pid: opts_proy_pend.get(pid, str(pid)),
            placeholder="Selecciona proyectos pendientes para asociar y distribuir en tu horario laboral"
            if opts_proy_pend else "No hay proyectos pendientes sin cliente o sin bloques",
            disabled=not bool(opts_proy_pend),
        )
        st.button("Registrar cliente", type="primary", icon=":material/add:", on_click=registrar_cliente, key="btn_reg_cli")

    with st.container(key="panel_filtros_cli"):
        q = st.text_input("Buscar", key="fc_q", placeholder="Buscar por RUT, nombre, empresa o correo")
        st.button("Limpiar filtros", key="fc_limpiar", on_click=limpiar_filtros, args=("fc_",))
    v = c
    if q:
        pat = q.strip().lower()
        txt = (
            v["rut"].fillna("") + " " + v["nombre_cliente"].fillna("") + " "
            + v["nombre_empresa"].fillna("") + " " + v["correo_cliente"].fillna("")
        ).str.lower()
        v = v[txt.str.contains(pat, regex=False)]
    with st.container(key="panel_lista_cli"):
        panel_cab("Listado de clientes", f"{len(v)} de {len(c)} clientes")
        lista_clientes_html(v, conteo)
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Tutorías
# ══════════════════════════════════════════════════════════════════════
def lista_tutorias_html(tut: pd.DataFrame, th: pd.DataFrame):
    if tut.empty:
        md('<div class="ctx" style="padding:18px 0;text-align:center">Aún no hay tutorías registradas.</div>')
        return

    filas_html = (
        '<div class="lista"><div class="fila cab cols-tut">'
        '<div>ID</div><div>Tutoría</div><div>Inicio</div><div>Término</div><div>Día</div><div>Horario</div>'
        '</div>'
    )
    total_bloques = 0
    for r in tut.sort_values("fecha_inicio", ascending=False, na_position="last").to_dict("records"):
        idt = entero(r.get("id_tutoria"))
        nom = limpio(r.get("nombre")) or "—"
        f_ini = fecha_txt(r.get("fecha_inicio"))
        f_fin = fecha_txt(r.get("fecha_fin"))
        sub_h = th[th["id_tutoria"].map(entero) == idt] if not th.empty else pd.DataFrame()

        if sub_h.empty:
            total_bloques += 1
            filas_html += (
                f'<div class="fila cols-tut">'
                f'<div><span class="chip">#{idt if idt is not None else "—"}</span></div>'
                f'<div><div class="nom">{esc(nom)}</div><div class="sub">Sin horario asignado</div></div>'
                f'<div>{esc(f_ini)}</div>'
                f'<div>{esc(f_fin)}</div>'
                f'<div><span class="badge b-ini">—</span></div>'
                f'<div><span class="ctx">Sin horario</span></div>'
                f'</div>'
            )
        else:
            for h in sub_h.to_dict("records"):
                total_bloques += 1
                ds = entero(h.get("dia_semana"))
                dia_lbl = etiqueta_dia_tutoria(ds, r.get("fecha_inicio"), r.get("fecha_fin"))
                horario_lbl = formato_rango_horario(hora_txt(h.get("hora_inicio")), hora_txt(h.get("hora_fin")))
                filas_html += (
                    f'<div class="fila cols-tut">'
                    f'<div><span class="chip">#{idt if idt is not None else "—"}</span></div>'
                    f'<div><div class="nom">{esc(nom)}</div></div>'
                    f'<div>{esc(f_ini)}</div>'
                    f'<div>{esc(f_fin)}</div>'
                    f'<div><span class="badge b-term">{esc(dia_lbl)}</span></div>'
                    f'<div><b>{esc(horario_lbl or "—")}</b></div>'
                    f'</div>'
                )
    filas_html += "</div>"
    md(filas_html)
    md(f'<div class="resumen-lista">{len(tut)} tutoría(s) · {total_bloques} bloque(s) semanal(es) registrados</div>')


def pg_tutorias():
    hoy = date.today()
    encabezado("Tutorías", "Registro y gestión de tutorías académicas y sus horarios semanales.")

    if ss.pop("_limpiar_tut_nom", False):
        ss["tut_nom"] = ""

    if ss.get("tut_msg"):
        tipo_m, txt_m = ss.pop("tut_msg")
        banner("Tutorías", txt_m, tipo_m)

    with st.container(key="panel_reg_tutoria"):
        panel_cab("Registrar nueva tutoría", "Define el nombre de la tutoría, el período de vigencia y sus días semanales.")
        tnom = st.text_input("Nombre de la tutoría *", key="tut_nom", placeholder="Tutoría de Matemáticas")
        ta, tb = st.columns(2)
        tf_ini = ta.date_input("Fecha de inicio *", value=hoy, format="DD/MM/YYYY", key="tut_fini")
        tf_fin = tb.date_input("Fecha de término *", value=hoy, format="DD/MM/YYYY", key="tut_ffin")

        dias_validos = dias_presentes_en_rango(tf_ini, tf_fin)
        if tf_fin < tf_ini:
            st.error("La fecha de término debe ser igual o posterior a la fecha de inicio.")
        else:
            if tf_ini == tf_fin:
                st.caption(f"El {tf_ini:%d/%m/%Y} corresponde a día {dias_validos[0]}.")
            elif len(dias_validos) < 7:
                st.caption(f"Días incluidos entre {tf_ini:%d/%m/%Y} y {tf_fin:%d/%m/%Y}: {', '.join(dias_validos)}.")

        if "tut_dias" in ss:
            ss["tut_dias"] = [d for d in ss["tut_dias"] if d in dias_validos]

        todos_tut = st.checkbox(
            "Seleccionar todos los días del rango",
            key="tut_todos_dias",
            disabled=len(dias_validos) <= 1,
        )
        if todos_tut and dias_validos:
            ss["tut_dias"] = list(dias_validos)

        dias_tut_sel = st.multiselect(
            "Días de la semana *",
            options=dias_validos,
            default=dias_validos if (todos_tut or len(dias_validos) == 1) else (dias_validos[:1] if dias_validos else []),
            key="tut_dias",
            placeholder="Selecciona uno o más días",
            disabled=not bool(dias_validos),
        )
        th1, th2 = st.columns(2)
        thi = th1.time_input("Hora inicio *", value=time(10, 0), key="tut_hi")
        thf = th2.time_input("Hora fin *", value=time(12, 0), key="tut_hf")

        if st.button("Registrar tutoría", type="primary", icon=":material/add:", key="btn_reg_tut"):
            dias_fuera = [d for d in dias_tut_sel if d not in dias_validos]
            if not (tnom or "").strip():
                st.error("Ingresa el nombre de la tutoría.")
            elif tf_fin < tf_ini:
                st.error("La fecha de término debe ser igual o posterior a la fecha de inicio.")
            elif not dias_tut_sel:
                st.error("Selecciona al menos un día de la semana.")
            elif dias_fuera:
                st.error(
                    f"Los días {', '.join(dias_fuera)} no ocurren entre {tf_ini:%d/%m/%Y} y {tf_fin:%d/%m/%Y}."
                )
            elif thi >= thf:
                st.error("La hora de inicio debe ser anterior a la hora de fin.")
            else:
                try:
                    r_tut = sb().table("tutoria").insert({
                        "nombre": tnom.strip(),
                        "fecha_inicio": tf_ini.isoformat(),
                        "fecha_fin": tf_fin.isoformat(),
                    }).execute()
                    idt = entero((r_tut.data or [{}])[0].get("id_tutoria"))
                    if idt is not None:
                        filas_hor = [
                            {
                                "id_tutoria": idt,
                                "dia_semana": DIAS_MAP_1_7[d],
                                "hora_inicio": thi.strftime("%H:%M:%S"),
                                "hora_fin": thf.strftime("%H:%M:%S"),
                            }
                            for d in dias_tut_sel
                        ]
                        sb().table("tutoria_horario").insert(filas_hor).execute()

                    for d in dias_tut_sel:
                        guardar_en_planilla_automatico("planilla", {
                            "tipo_registro": "tutoria",
                            "id_registro": idt or "",
                            "nombre": f"{tnom.strip()} ({d})",
                            "fecha_inicio": tf_ini.isoformat(),
                            "fecha_termino_estimada": tf_fin.isoformat(),
                            "hora_inicio": thi.strftime("%H:%M"),
                            "hora_fin": thf.strftime("%H:%M"),
                        })

                    ss["_limpiar_tut_nom"] = True
                    invalidar()
                    ss["tut_msg"] = ("ok", f"Tutoría registrada correctamente para {', '.join(dias_tut_sel)}.")
                    st.rerun()
                except Exception as e:  # noqa: BLE001
                    st.error(f"No se pudo registrar la tutoría: {e}")

    tut = consulta("tutoria")
    th = consulta("tutoria_horario")
    with st.container(key="panel_lista_tutorias"):
        panel_cab("Tutorías registradas", f"{len(tut)} tutorías en el sistema")
        lista_tutorias_html(tut, th)
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Personal
# ══════════════════════════════════════════════════════════════════════
def lista_jornadas_html(ht_df: pd.DataFrame):
    if ht_df.empty:
        md('<div class="ctx" style="padding:14px 0">No hay jornadas configuradas aún.</div>')
        return
    h = (
        '<div class="lista"><div class="fila cab cols-jor">'
        '<div>Día</div><div>Horario</div><div>Vigencia</div><div>Estado</div>'
        '</div>'
    )
    for r in ht_df.to_dict("records"):
        ds = entero(r.get("dia_semana"))
        dia_lbl = NUM_A_DIA.get(ds, "—") if ds is not None else "—"
        horario_lbl = formato_rango_horario(hora_txt(r.get("hora_inicio")), hora_txt(r.get("hora_fin")))
        v_desde = fecha_txt(r.get("vigente_desde"))
        v_hasta = fecha_txt(r.get("vigente_hasta"))
        vigencia_lbl = f"Desde {v_desde}" if v_hasta == "—" else f"{v_desde} – {v_hasta}"
        activo = r.get("activo") is not False
        estado_badge = '<span class="badge b-term">● Activo</span>' if activo else '<span class="badge b-ini">● Inactivo</span>'
        h += (
            f'<div class="fila cols-jor">'
            f'<div><span class="badge b-curso">{esc(dia_lbl)}</span></div>'
            f'<div><div class="nom">{esc(horario_lbl or "—")}</div></div>'
            f'<div><div class="sub" style="font-size:12px;color:#20243c">{esc(vigencia_lbl)}</div></div>'
            f'<div>{estado_badge}</div>'
            f'</div>'
        )
    md(h + "</div>")


def lista_bloqueos_html(blq_df: pd.DataFrame):
    if blq_df.empty:
        md('<div class="ctx" style="padding:14px 0">No hay bloqueos de horario registrados.</div>')
        return
    h = (
        '<div class="lista"><div class="fila cab cols-blq">'
        '<div>Tipo</div><div>Motivo</div><div>Fechas</div><div>Horario</div>'
        '</div>'
    )
    for r in blq_df.sort_values("fecha_inicio", ascending=False, na_position="last").to_dict("records"):
        tipo_raw = (_a_texto(r.get("tipo")) or "Personal").capitalize()
        badge_cls = "b-alta" if tipo_raw.lower() == "vacaciones" else ("b-media" if tipo_raw.lower() == "ocupado" else "b-per")
        motivo = limpio(r.get("motivo")) or "Sin motivo especificado"
        f_ini = fecha_txt(r.get("fecha_inicio"))
        f_fin = fecha_txt(r.get("fecha_fin"))
        fechas_lbl = f_ini if f_ini == f_fin or f_fin == "—" else f"{f_ini} – {f_fin}"
        horario_lbl = formato_rango_bloqueo(hora_txt(r.get("hora_inicio")), hora_txt(r.get("hora_fin")))
        h += (
            f'<div class="fila cols-blq">'
            f'<div><span class="badge {badge_cls}">{esc(tipo_raw)}</span></div>'
            f'<div><div class="nom">{esc(motivo)}</div></div>'
            f'<div>{esc(fechas_lbl)}</div>'
            f'<div><b>{esc(horario_lbl)}</b></div>'
            f'</div>'
        )
    md(h + "</div>")


def _buscar_cruces_horario(
    horarios_ex: list[dict],
    dias_sel: list[str],
    ini_m: int,
    fin_m: int,
    v_desde: date | None,
    v_hasta: date | None,
    excluir_id: int | None = None,
) -> list[str]:
    n_vd = v_desde or date.min
    n_vh = v_hasta or date.max
    cruces: list[str] = []
    for d in dias_sel:
        ds_num = DIAS_MAP_1_7[d]
        for hx in horarios_ex:
            if excluir_id is not None and entero(hx.get("id_horario")) == excluir_id:
                continue
            if hx.get("activo") is False:
                continue
            if entero(hx.get("dia_semana")) != ds_num:
                continue
            ex_vd = _fecha_ag(hx.get("vigente_desde")) or date.min
            ex_vh = _fecha_ag(hx.get("vigente_hasta")) or date.max
            if max(ex_vd, n_vd) > min(ex_vh, n_vh):
                continue
            ex_ini = _min_ag(hx.get("hora_inicio"))
            ex_fin = _min_ag(hx.get("hora_fin"))
            if ex_ini is not None and ex_fin is not None and ini_m < ex_fin and ex_ini < fin_m:
                rango_ex = formato_rango_horario(hora_txt(hx.get("hora_inicio")), hora_txt(hx.get("hora_fin")))
                cruces.append(f"{d} ({rango_ex})")
                break
    return cruces


def pg_personal():
    hoy = date.today()
    u_adm = ss.get("usuario") or {}
    encabezado("Personal", "Gestión de horario de trabajo, bloqueos personales y datos de la cuenta.")

    if ss.pop("_limpiar_blq_mot", False):
        ss["blq_mot"] = ""
    if ss.pop("_limpiar_adm_pw", False):
        ss["adm_pw_nueva"] = ""
        ss["adm_pw_conf"] = ""

    if ss.get("pers_msg"):
        tipo_p, txt_p = ss.pop("pers_msg")
        banner("Personal", txt_p, tipo_p)

    c1, c2 = st.columns(2)
    with c1:
        with st.container(key="panel_pers_jornada"):
            panel_cab("Horario de trabajo", "Define tu jornada laboral semanal y su vigencia.")
            todos_ht = st.checkbox("Seleccionar todos los días", key="ht_todos_dias")
            hdias_sel = st.multiselect(
                "Días de la semana",
                options=DIAS_SEMANA,
                default=DIAS_SEMANA if todos_ht else ["Lun", "Mar", "Mié", "Jue", "Vie"],
                key="ht_dias",
                placeholder="Selecciona uno o más días",
            )
            hh1, hh2 = st.columns(2)
            hhi = hh1.time_input("Inicio jornada", value=time(9, 0), key="ht_hi")
            hhf = hh2.time_input("Fin jornada", value=time(18, 0), key="ht_hf")
            v1, v2 = st.columns(2)
            hv_desde = v1.date_input("Vigente desde", value=hoy, format="DD/MM/YYYY", key="ht_vdesde")
            hv_hasta = v2.date_input("Vigente hasta (opcional)", value=None, format="DD/MM/YYYY", key="ht_vhasta")
            if st.button("Guardar horario laboral", type="primary", icon=":material/check:", key="btn_reg_ht", use_container_width=True):
                if not hdias_sel:
                    st.error("Selecciona al menos un día de la semana.")
                elif hhi >= hhf:
                    st.error("La hora de inicio debe ser anterior a la hora de fin.")
                elif hv_hasta is not None and hv_hasta < hv_desde:
                    st.error("La fecha «Vigente hasta» no puede ser anterior a «Vigente desde».")
                else:
                    try:
                        try:
                            horarios_ex = sb().table("horario_trabajo").select("*").execute().data or []
                        except Exception:  # noqa: BLE001
                            horarios_ex = consulta("horario_trabajo").to_dict("records")
                        nuevo_ini_m = hhi.hour * 60 + hhi.minute
                        nuevo_fin_m = hhf.hour * 60 + hhf.minute
                        cruces = _buscar_cruces_horario(
                            horarios_ex, hdias_sel, nuevo_ini_m, nuevo_fin_m, hv_desde, hv_hasta,
                        )
                        if cruces:
                            st.error(
                                "Ya existe una jornada activa que se cruza en el horario y vigencia seleccionados: "
                                + ", ".join(cruces)
                                + "."
                            )
                        else:
                            filas_ht = [
                                {
                                    "dia_semana": DIAS_MAP_1_7[d],
                                    "hora_inicio": hhi.strftime("%H:%M:%S"),
                                    "hora_fin": hhf.strftime("%H:%M:%S"),
                                    "vigente_desde": hv_desde.isoformat(),
                                    "vigente_hasta": hv_hasta.isoformat() if hv_hasta is not None else None,
                                    "activo": True,
                                }
                                for d in hdias_sel
                            ]
                            sb().table("horario_trabajo").insert(filas_ht).execute()
                            invalidar()
                            ss["pers_msg"] = ("ok", f"Horario laboral guardado correctamente ({', '.join(hdias_sel)}).")
                            st.rerun()
                    except Exception as e:  # noqa: BLE001
                        st.error(f"Error al guardar horario: {e}")

    with c2:
        with st.container(key="panel_pers_bloqueo"):
            panel_cab("Bloquear horario", "Registra bloqueos de todo el día o por tramo horario y reagenda sesiones afectadas.")
            btipo = st.selectbox("Tipo de bloqueo", TIPOS_BLOQUEO, key="blq_tipo")
            bmot = st.text_input("Motivo", key="blq_mot", placeholder="Ej: Vacaciones, trámite médico o reunión")
            ba, bb = st.columns(2)
            bf_ini = ba.date_input("Desde", value=hoy, format="DD/MM/YYYY", key="blq_fini")
            bf_fin = bb.date_input("Hasta", value=hoy, format="DD/MM/YYYY", key="blq_ffin")
            blq_todo_dia = st.checkbox("Todo el día", value=True, key="blq_todo_dia")
            if not blq_todo_dia:
                bh1, bh2 = st.columns(2)
                bhi = bh1.time_input("Hora inicio", value=time(9, 0), key="blq_hi")
                bhf = bh2.time_input("Hora fin", value=time(18, 0), key="blq_hf")
            else:
                bhi = None
                bhf = None
            if st.button("Registrar bloqueo", type="primary", icon=":material/block:", key="btn_reg_blq", use_container_width=True):
                if bf_fin < bf_ini:
                    st.error("La fecha final debe ser igual o posterior a la inicial.")
                elif not blq_todo_dia and bhi is not None and bhf is not None and bhi >= bhf:
                    st.error("La hora de inicio del bloqueo debe ser anterior a la hora de fin.")
                else:
                    try:
                        payload_blq = {
                            "tipo": btipo.strip().lower(),
                            "motivo": (bmot or "").strip() or None,
                            "fecha_inicio": bf_ini.isoformat(),
                            "fecha_fin": bf_fin.isoformat(),
                            "hora_inicio": bhi.strftime("%H:%M:%S") if (not blq_todo_dia and bhi is not None) else None,
                            "hora_fin": bhf.strftime("%H:%M:%S") if (not blq_todo_dia and bhf is not None) else None,
                        }
                        res_blq = sb().table("bloqueo_horario").insert(payload_blq).execute()
                        id_blq = entero(((res_blq.data or [{}])[0]).get("id_bloqueo"))
                        guardar_en_planilla_automatico("planilla", {
                            **payload_blq,
                            "tipo_registro": "bloqueo_horario",
                            "id_registro": id_blq or "",
                            "nombre": payload_blq["motivo"] or btipo,
                            "fecha_termino_estimada": payload_blq["fecha_fin"],
                        })
                        msg_reag = reagendar_por_bloqueo(bf_ini, bf_fin, bhi, bhf)
                        ss["_limpiar_blq_mot"] = True
                        invalidar()
                        ss["pers_msg"] = ("ok", f"Bloqueo registrado. {msg_reag}")
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        st.error(f"Error al registrar bloqueo: {e}")

            if st.button("Limpiar sesiones en bloqueos existentes", icon=":material/autorenew:", key="btn_reag_blq_pers", use_container_width=True):
                msg_reag = reagendar_por_bloqueo()
                ss["pers_msg"] = ("ok", msg_reag)
                st.rerun()

    with st.container(key="panel_pers_cuenta"):
        panel_cab("Datos de contacto y contraseña", "Actualiza tu correo electrónico, teléfono o contraseña de acceso.")
        ca, cb = st.columns(2)
        adm_correo_new = ca.text_input("Correo electrónico *", value=_a_texto(u_adm.get("correo")), key="adm_pf_correo")
        adm_tel_new = cb.text_input("Teléfono", value=_a_texto(u_adm.get("telefono")), key="adm_pf_tel", placeholder="+56 9 1234 5678")
        if st.button("Actualizar datos de contacto", type="primary", icon=":material/save:", key="btn_adm_datos"):
            if not valida_correo(adm_correo_new):
                st.error("Ingresa un correo electrónico válido.")
            elif adm_tel_new and not valida_telefono(adm_tel_new):
                st.error("Ingresa un teléfono válido.")
            else:
                try:
                    id_adm = entero(u_adm.get("id_admin"))
                    adm_tel_norm = normalizar_telefono_cl(adm_tel_new) if (adm_tel_new or "").strip() else None
                    cambios_adm = {
                        "correo": adm_correo_new.strip(),
                        "telefono": adm_tel_norm,
                    }
                    if id_adm is not None:
                        sb().table("administrador").update(cambios_adm).eq("id_admin", id_adm).execute()
                    if adm_correo_new.strip().lower() != _a_texto(u_adm.get("correo")).lower():
                        try:
                            sb().auth.update_user({"email": adm_correo_new.strip()})
                        except Exception:  # noqa: BLE001
                            pass
                    ss["usuario"] = {**u_adm, **cambios_adm}
                    invalidar()
                    ss["pers_msg"] = ("ok", "Datos de contacto del administrador actualizados correctamente.")
                    st.rerun()
                except Exception as e:  # noqa: BLE001
                    st.error(f"No se pudieron actualizar los datos: {e}")

        md('<div class="divisor"></div>')
        p1, p2 = st.columns(2)
        pw_nueva = p1.text_input("Nueva contraseña", type="password", key="adm_pw_nueva", placeholder="Mínimo 6 caracteres")
        pw_conf = p2.text_input("Confirmar nueva contraseña", type="password", key="adm_pw_conf", placeholder="Repite la nueva contraseña")
        if st.button("Cambiar contraseña", icon=":material/lock:", key="btn_adm_pw"):
            if len(pw_nueva or "") < 6:
                st.error("La contraseña debe tener al menos 6 caracteres.")
            elif pw_nueva != pw_conf:
                st.error("Las contraseñas no coinciden.")
            else:
                try:
                    sb().auth.update_user({"password": pw_nueva})
                    ss["_limpiar_adm_pw"] = True
                    ss["pers_msg"] = ("ok", "Contraseña actualizada correctamente.")
                    st.rerun()
                except Exception as e:  # noqa: BLE001
                    st.error(f"No se pudo cambiar la contraseña: {e}")

    ht_df = consulta("horario_trabajo")
    blq_df = consulta("bloqueo_horario")
    with st.container(key="panel_pers_disp"):
        panel_cab("Disponibilidad y resumen personal", "Consulta tus jornadas configuradas y bloqueos activos.")
        d_a, d_b = st.columns(2)
        with d_a:
            md(f'<div class="sec-title" style="margin-bottom:8px">Jornadas laborales registradas <span class="ctx">({len(ht_df)})</span></div>')
            lista_jornadas_html(ht_df)
        with d_b:
            md(f'<div class="sec-title" style="margin-bottom:8px">Bloqueos de horario registrados <span class="ctx">({len(blq_df)})</span></div>')
            lista_bloqueos_html(blq_df)

    with st.container(key="panel_pers_gestion"):
        panel_cab(
            "Modificar o eliminar jornadas y bloqueos",
            "Edita o elimina jornadas laborales y bloqueos ya registrados en tu agenda.",
        )
        g1, g2 = st.columns(2)

        with g1:
            md('<div class="sec-title" style="margin-bottom:8px">Jornadas laborales</div>')
            ht_opts: dict[int, dict] = {}
            for r in ht_df.to_dict("records"):
                idh = entero(r.get("id_horario"))
                if idh is not None:
                    ht_opts[idh] = r

            if not ht_opts:
                md('<div class="ctx">No hay jornadas laborales registradas para modificar o eliminar.</div>')
            else:
                def _fmt_ht(idh_sel: int) -> str:
                    row = ht_opts.get(idh_sel, {})
                    ds = entero(row.get("dia_semana"))
                    d_lbl = NUM_A_DIA.get(ds, "—") if ds is not None else "—"
                    h_lbl = formato_rango_horario(hora_txt(row.get("hora_inicio")), hora_txt(row.get("hora_fin"))) or "—"
                    vd_lbl = fecha_txt(row.get("vigente_desde"))
                    vh_lbl = fecha_txt(row.get("vigente_hasta"))
                    vig_lbl = f"Desde {vd_lbl}" if vh_lbl == "—" else f"{vd_lbl} – {vh_lbl}"
                    est_lbl = "Activo" if row.get("activo") is not False else "Inactivo"
                    return f"#{idh_sel} · {d_lbl} · {h_lbl} · {vig_lbl} ({est_lbl})"

                sel_ht_id = st.selectbox(
                    "Selecciona una jornada",
                    options=list(ht_opts.keys()),
                    format_func=_fmt_ht,
                    key="edit_ht_sel_id",
                )
                ht_sel = ht_opts[sel_ht_id]
                ds_cur = entero(ht_sel.get("dia_semana"))
                dia_cur = NUM_A_DIA.get(ds_cur, DIAS_SEMANA[0]) if ds_cur is not None else DIAS_SEMANA[0]
                if dia_cur not in DIAS_SEMANA:
                    dia_cur = DIAS_SEMANA[0]
                hi_cur_m = _min_ag(ht_sel.get("hora_inicio"))
                hf_cur_m = _min_ag(ht_sel.get("hora_fin"))
                hi_cur_t = time(hi_cur_m // 60, hi_cur_m % 60) if hi_cur_m is not None else time(9, 0)
                hf_cur_t = time(hf_cur_m // 60, hf_cur_m % 60) if hf_cur_m is not None else time(18, 0)
                vd_cur = _fecha_ag(ht_sel.get("vigente_desde")) or hoy
                vh_cur = _fecha_ag(ht_sel.get("vigente_hasta"))
                act_cur = ht_sel.get("activo") is not False

                e_dia = st.selectbox(
                    "Día de la semana",
                    options=DIAS_SEMANA,
                    index=DIAS_SEMANA.index(dia_cur),
                    key=f"edit_ht_dia_{sel_ht_id}",
                )
                eh1, eh2 = st.columns(2)
                e_hi = eh1.time_input("Inicio jornada", value=hi_cur_t, key=f"edit_ht_hi_{sel_ht_id}")
                e_hf = eh2.time_input("Fin jornada", value=hf_cur_t, key=f"edit_ht_hf_{sel_ht_id}")
                ev1, ev2 = st.columns(2)
                e_vd = ev1.date_input("Vigente desde", value=vd_cur, format="DD/MM/YYYY", key=f"edit_ht_vd_{sel_ht_id}")
                e_vh = ev2.date_input("Vigente hasta (opcional)", value=vh_cur, format="DD/MM/YYYY", key=f"edit_ht_vh_{sel_ht_id}")
                e_act = st.checkbox("Jornada activa", value=act_cur, key=f"edit_ht_act_{sel_ht_id}")

                bh1, bh2 = st.columns(2)
                if bh1.button("Guardar cambios", type="primary", icon=":material/save:", key=f"btn_upd_ht_{sel_ht_id}", use_container_width=True):
                    if e_hi >= e_hf:
                        st.error("La hora de inicio debe ser anterior a la hora de fin.")
                    elif e_vh is not None and e_vh < e_vd:
                        st.error("La fecha «Vigente hasta» no puede ser anterior a «Vigente desde».")
                    else:
                        try:
                            try:
                                horarios_ex = sb().table("horario_trabajo").select("*").execute().data or []
                            except Exception:  # noqa: BLE001
                                horarios_ex = consulta("horario_trabajo").to_dict("records")
                            cruces_upd = (
                                _buscar_cruces_horario(
                                    horarios_ex,
                                    [e_dia],
                                    e_hi.hour * 60 + e_hi.minute,
                                    e_hf.hour * 60 + e_hf.minute,
                                    e_vd,
                                    e_vh,
                                    excluir_id=sel_ht_id,
                                )
                                if e_act
                                else []
                            )
                            if cruces_upd:
                                st.error(
                                    "Ya existe otra jornada activa que se cruza en el horario y vigencia seleccionados: "
                                    + ", ".join(cruces_upd)
                                    + "."
                                )
                            else:
                                sb().table("horario_trabajo").update({
                                    "dia_semana": DIAS_MAP_1_7[e_dia],
                                    "hora_inicio": e_hi.strftime("%H:%M:%S"),
                                    "hora_fin": e_hf.strftime("%H:%M:%S"),
                                    "vigente_desde": e_vd.isoformat(),
                                    "vigente_hasta": e_vh.isoformat() if e_vh is not None else None,
                                    "activo": bool(e_act),
                                }).eq("id_horario", sel_ht_id).execute()
                                invalidar()
                                ss["pers_msg"] = ("ok", f"Jornada laboral #{sel_ht_id} actualizada correctamente.")
                                st.rerun()
                        except Exception as e:  # noqa: BLE001
                            st.error(f"Error al actualizar jornada: {e}")

                if bh2.button("Eliminar jornada", icon=":material/delete:", key=f"btn_del_ht_{sel_ht_id}", use_container_width=True):
                    try:
                        sb().table("horario_trabajo").delete().eq("id_horario", sel_ht_id).execute()
                        invalidar()
                        ss["pers_msg"] = ("ok", f"Jornada laboral #{sel_ht_id} eliminada correctamente.")
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        st.error(f"Error al eliminar jornada: {e}")

        with g2:
            md('<div class="sec-title" style="margin-bottom:8px">Bloqueos de horario</div>')
            blq_opts: dict[int, dict] = {}
            blq_ord = blq_df.sort_values("fecha_inicio", ascending=False, na_position="last") if not blq_df.empty else blq_df
            for r in blq_ord.to_dict("records"):
                idb = entero(r.get("id_bloqueo"))
                if idb is not None:
                    blq_opts[idb] = r

            if not blq_opts:
                md('<div class="ctx">No hay bloqueos de horario registrados para modificar o eliminar.</div>')
            else:
                def _fmt_blq(idb_sel: int) -> str:
                    row = blq_opts.get(idb_sel, {})
                    t_lbl = (_a_texto(row.get("tipo")) or "Personal").capitalize()
                    m_lbl = limpio(row.get("motivo")) or "Sin motivo"
                    fi_lbl = fecha_txt(row.get("fecha_inicio"))
                    ff_lbl = fecha_txt(row.get("fecha_fin"))
                    fs_lbl = fi_lbl if fi_lbl == ff_lbl or ff_lbl == "—" else f"{fi_lbl} – {ff_lbl}"
                    hr_lbl = formato_rango_bloqueo(hora_txt(row.get("hora_inicio")), hora_txt(row.get("hora_fin")))
                    return f"#{idb_sel} · {t_lbl} · {m_lbl} · {fs_lbl} ({hr_lbl})"

                sel_blq_id = st.selectbox(
                    "Selecciona un bloqueo",
                    options=list(blq_opts.keys()),
                    format_func=_fmt_blq,
                    key="edit_blq_sel_id",
                )
                blq_sel = blq_opts[sel_blq_id]
                tipo_cur_low = _a_texto(blq_sel.get("tipo")).lower()
                idx_tipo = next((i for i, t in enumerate(TIPOS_BLOQUEO) if t.lower() == tipo_cur_low), 0)
                mot_cur = _a_texto(blq_sel.get("motivo"))
                fini_cur = _fecha_ag(blq_sel.get("fecha_inicio")) or hoy
                ffin_cur = _fecha_ag(blq_sel.get("fecha_fin")) or fini_cur
                hi_blq_s = hora_txt(blq_sel.get("hora_inicio"))
                hf_blq_s = hora_txt(blq_sel.get("hora_fin"))
                todo_dia_cur = (
                    (not hi_blq_s and not hf_blq_s)
                    or (hi_blq_s.startswith("00:00") and (not hf_blq_s or hf_blq_s.startswith("00:00")))
                )
                hi_blq_m = _min_ag(hi_blq_s)
                hf_blq_m = _min_ag(hf_blq_s)
                hi_blq_t = time(hi_blq_m // 60, hi_blq_m % 60) if (not todo_dia_cur and hi_blq_m is not None) else time(9, 0)
                hf_blq_t = time(hf_blq_m // 60, hf_blq_m % 60) if (not todo_dia_cur and hf_blq_m is not None) else time(18, 0)

                eb_tipo = st.selectbox("Tipo de bloqueo", TIPOS_BLOQUEO, index=idx_tipo, key=f"edit_blq_tipo_{sel_blq_id}")
                eb_mot = st.text_input("Motivo", value=mot_cur, key=f"edit_blq_mot_{sel_blq_id}", placeholder="Ej: Vacaciones, trámite médico o reunión")
                eba, ebb = st.columns(2)
                eb_fini = eba.date_input("Desde", value=fini_cur, format="DD/MM/YYYY", key=f"edit_blq_fini_{sel_blq_id}")
                eb_ffin = ebb.date_input("Hasta", value=ffin_cur, format="DD/MM/YYYY", key=f"edit_blq_ffin_{sel_blq_id}")
                eb_todo_dia = st.checkbox("Todo el día", value=todo_dia_cur, key=f"edit_blq_td_{sel_blq_id}")
                if not eb_todo_dia:
                    ebh1, ebh2 = st.columns(2)
                    eb_hi = ebh1.time_input("Hora inicio", value=hi_blq_t, key=f"edit_blq_hi_{sel_blq_id}")
                    eb_hf = ebh2.time_input("Hora fin", value=hf_blq_t, key=f"edit_blq_hf_{sel_blq_id}")
                else:
                    eb_hi = None
                    eb_hf = None

                bb1, bb2 = st.columns(2)
                if bb1.button("Guardar cambios", type="primary", icon=":material/save:", key=f"btn_upd_blq_{sel_blq_id}", use_container_width=True):
                    if eb_ffin < eb_fini:
                        st.error("La fecha final debe ser igual o posterior a la inicial.")
                    elif not eb_todo_dia and eb_hi is not None and eb_hf is not None and eb_hi >= eb_hf:
                        st.error("La hora de inicio del bloqueo debe ser anterior a la hora de fin.")
                    else:
                        try:
                            sb().table("bloqueo_horario").update({
                                "tipo": eb_tipo.strip().lower(),
                                "motivo": (eb_mot or "").strip() or None,
                                "fecha_inicio": eb_fini.isoformat(),
                                "fecha_fin": eb_ffin.isoformat(),
                                "hora_inicio": eb_hi.strftime("%H:%M:%S") if (not eb_todo_dia and eb_hi is not None) else None,
                                "hora_fin": eb_hf.strftime("%H:%M:%S") if (not eb_todo_dia and eb_hf is not None) else None,
                            }).eq("id_bloqueo", sel_blq_id).execute()
                            invalidar()
                            msg_reag = reagendar_por_bloqueo(eb_fini, eb_ffin, eb_hi, eb_hf)
                            invalidar()
                            ss["pers_msg"] = ("ok", f"Bloqueo #{sel_blq_id} actualizado correctamente. {msg_reag}")
                            st.rerun()
                        except Exception as e:  # noqa: BLE001
                            st.error(f"Error al actualizar bloqueo: {e}")

                if bb2.button("Eliminar bloqueo", icon=":material/delete:", key=f"btn_del_blq_{sel_blq_id}", use_container_width=True):
                    try:
                        sb().table("bloqueo_horario").delete().eq("id_bloqueo", sel_blq_id).execute()
                        invalidar()
                        msg_reag = reagendar_por_bloqueo()
                        invalidar()
                        ss["pers_msg"] = ("ok", f"Bloqueo #{sel_blq_id} eliminado correctamente. {msg_reag}")
                        st.rerun()
                    except Exception as e:  # noqa: BLE001
                        st.error(f"Error al eliminar bloqueo: {e}")
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Calendario
# ══════════════════════════════════════════════════════════════════════
def mover_mes(delta: int):
    y, m = ss["cal_y"], ss["cal_m"] + delta
    if m < 1:
        y, m = y - 1, 12
    elif m > 12:
        y, m = y + 1, 1
    ss["cal_y"], ss["cal_m"] = y, m


def hoy_mes():
    hoy = hoy_agenda()
    ss["cal_y"], ss["cal_m"] = hoy.year, hoy.month
    ss["cal_dia_sel"] = hoy.isoformat()


def pg_calendario():
    hoy = hoy_agenda()
    ss.setdefault("cal_y", hoy.year)
    ss.setdefault("cal_m", hoy.month)
    y, m = ss["cal_y"], ss["cal_m"]

    _, ult_dia_mes = calendar.monthrange(y, m)
    dia_def = date(y, m, min(hoy.day, ult_dia_mes)) if (y == hoy.year and m == hoy.month) else date(y, m, 1)
    dia_sel_str = ss.get("cal_dia_sel")
    try:
        dia_sel = date.fromisoformat(dia_sel_str) if dia_sel_str else dia_def
    except ValueError:
        dia_sel = dia_def
    if dia_sel.year != y or dia_sel.month != m:
        dia_sel = dia_def
    ss["cal_dia_sel"] = dia_sel.isoformat()

    c_top1, c_top2 = st.columns([5.5, 2.2], vertical_alignment="center")
    with c_top1:
        encabezado("Calendario", "Todos los bloques del mes visibles y check diario para registrar bloques realizados.")
    with c_top2:
        if st.button("Reagendar choques con bloqueos", icon=":material/autorenew:", type="secondary",
                     key="btn_reag_cal", use_container_width=True):
            msg_r = reagendar_por_bloqueo()
            st.toast(msg_r)
            st.rerun()

    ev_df = eventos_calendario_df(y, m)

    with st.container(key="panel_cal"):
        a, b, c3, d = st.columns([1, 6, 1, 1.4], vertical_alignment="center")
        a.button("", icon=":material/chevron_left:", key="cal_prev", on_click=mover_mes, args=(-1,), use_container_width=True)
        with b:
            md(f'<div class="mes-t">{MESES[m - 1].capitalize()} de {y}</div>')
        c3.button("", icon=":material/chevron_right:", key="cal_next", on_click=mover_mes, args=(1,), use_container_width=True)
        d.button("Hoy", key="cal_hoy", on_click=hoy_mes, use_container_width=True)

        por_dia: dict[int, list] = {}
        for r in ev_df.to_dict("records"):
            por_dia.setdefault(int(r["fecha"].day), []).append(r)

        html_cal = '<div class="cal">' + "".join(f'<div class="dh">{d_nom}</div>' for d_nom in DIAS_SEMANA)
        for semana in calendar.Calendar(firstweekday=0).monthdatescalendar(y, m):
            for dia in semana:
                fuera = dia.month != m
                clase = "dc" + (" fuera" if fuera else "") + (" hoy" if dia == hoy else "")
                evs = ""
                if not fuera:
                    lista = sorted(por_dia.get(dia.day, []), key=lambda r: str(r["hora_inicio"]))
                    for r in lista:
                        cat = r["categoria"]
                        if cat == "Tutoría":
                            cl = "ev-real"
                        elif cat == "Bloqueo":
                            cl = "ev-canc"
                        elif cat == "Entrega":
                            cl = "ev-ent"
                        elif (r.get("estado_sesion") or "") == "realizada":
                            cl = "ev-real"
                        else:
                            cl = "ev-prog"
                        rango_h = (
                            formato_rango_bloqueo(r["hora_inicio"], r["hora_fin"])
                            if cat == "Bloqueo"
                            else formato_rango_horario(r["hora_inicio"], r["hora_fin"])
                        )
                        h_lbl = f"[{rango_h}] " if rango_h else ""
                        evs += f'<div class="ev {cl}">{esc(h_lbl)}{esc(r["titulo"])}</div>'
                html_cal += f'<div class="{clase}"><div class="dn">{dia.day}</div>{evs}</div>'
        md(html_cal + "</div>")
        md(
            '<div class="ctx">Leyenda: <span class="badge b-term">Tutoría / Bloque realizado</span> '
            '<span class="badge b-curso">Bloque de trabajo pendiente</span> '
            '<span class="badge b-media">Entrega</span> '
            '<span class="badge b-alta">Bloqueo</span></div>'
        )

    with st.container(key="panel_cal_dia"):
        sel_col1, sel_col2 = st.columns([2, 4], vertical_alignment="center")
        with sel_col1:
            dia_elegido = st.date_input(
                "Día a revisar",
                value=dia_sel,
                min_value=date(y, m, 1),
                max_value=date(y, m, ult_dia_mes),
                format="DD/MM/YYYY",
                key="cal_picker_dia",
            )
            if dia_elegido != dia_sel:
                ss["cal_dia_sel"] = dia_elegido.isoformat()
                st.rerun()

        evs_dia = (
            ev_df[ev_df["fecha"].dt.date == dia_elegido].sort_values("hora_inicio").to_dict("records")
            if not ev_df.empty else []
        )
        sesiones_dia = [e for e in evs_dia if e["categoria"] == "Sesión de trabajo" and e.get("id_sesion") is not None]
        hechas_dia = sum(1 for s in sesiones_dia if (s.get("estado_sesion") or "") == "realizada")

        with sel_col2:
            panel_cab(
                f"Bloques del {dia_elegido.strftime('%d/%m/%Y')}",
                f"{len(evs_dia)} evento(s) en el día · {hechas_dia}/{len(sesiones_dia)} bloque(s) de proyecto realizados",
            )

        if not evs_dia:
            md('<div class="ctx" style="padding:10px 0">No hay bloques ni eventos registrados este día.</div>')
        else:
            for idx_e, r in enumerate(evs_dia):
                cat = r["categoria"]
                rango_h = (
                    formato_rango_bloqueo(r["hora_inicio"], r["hora_fin"])
                    if cat == "Bloqueo"
                    else formato_rango_horario(r["hora_inicio"], r["hora_fin"], fallback_todo_dia=False)
                )
                if cat == "Sesión de trabajo" and r.get("id_sesion") is not None:
                    ids_ses = int(r["id_sesion"])
                    esta_hecha = (r.get("estado_sesion") or "") == "realizada"
                    col_chk, col_info = st.columns([0.9, 6.1], vertical_alignment="center")
                    with col_chk:
                        marcado = st.checkbox(
                            "Hecho",
                            value=esta_hecha,
                            key=f"chk_ses_{ids_ses}_{dia_elegido.isoformat()}_{idx_e}",
                        )
                        if marcado != esta_hecha:
                            marcar_sesion_realizada(ids_ses, marcado)
                            st.rerun()
                    with col_info:
                        cls_card = "bloque-dia-card hecho" if esta_hecha else "bloque-dia-card"
                        md(
                            f'<div class="{cls_card}">'
                            f'<div><b>{esc(rango_h)}</b> · {esc(r["titulo"])}</div>'
                            f'<div>{badge_estado(ESTADO_TERMINADO if esta_hecha else ESTADO_EN_CURSO)}</div>'
                            f'</div>'
                        )
                else:
                    badge_cls = "b-term" if cat == "Tutoría" else ("b-alta" if cat == "Bloqueo" else "b-media")
                    md(
                        f'<div class="bloque-dia-card">'
                        f'<div><b>{esc(rango_h or "—")}</b> · {esc(r["titulo"])} <span class="ctx">({esc(r["detalle"])})</span></div>'
                        f'<div><span class="badge {badge_cls}">{esc(cat)}</span></div>'
                        f'</div>'
                    )

    with st.container(key="panel_cal_lista"):
        panel_cab(f"Agenda de {MESES[m - 1]} de {y}", f"{len(ev_df)} eventos en el mes")
        if ev_df.empty:
            md('<div class="ctx" style="padding:12px 0">No hay eventos registrados este mes.</div>')
        else:
            t = ev_df.sort_values(["fecha", "hora_inicio"]).copy()
            t["Fecha"] = t["fecha"].dt.strftime("%d/%m/%Y")
            t["Horario"] = t.apply(
                lambda r: (
                    formato_rango_bloqueo(r["hora_inicio"], r["hora_fin"])
                    if r["categoria"] == "Bloqueo"
                    else formato_rango_horario(r["hora_inicio"], r["hora_fin"], fallback_todo_dia=False)
                ),
                axis=1,
            )
            st.dataframe(
                t[["Fecha", "Horario", "categoria", "titulo", "detalle"]]
                .rename(columns={"categoria": "Tipo", "titulo": "Evento", "detalle": "Detalle"}),
                use_container_width=True, hide_index=True,
            )
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Informes
# ══════════════════════════════════════════════════════════════════════
def excel_informe() -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nombre, hoja in (("proyecto", "Proyectos"), ("cliente", "Clientes"),
                             ("proyecto_etapa", "Etapas"), ("tutoria", "Tutorías")):
            consulta(nombre).to_excel(w, sheet_name=hoja, index=False)
    return buf.getvalue()


def _normalizar_url_looker(url_raw: str | None) -> tuple[str, str]:
    raw = _a_texto(url_raw)
    if not raw:
        return "", ""
    if not re.match(r"^https?://", raw, flags=re.IGNORECASE):
        return "", ""
    embed_url = raw
    if "/embed/" not in raw and "/reporting/" in raw:
        embed_url = raw.replace("/reporting/", "/embed/reporting/", 1)
    open_url = raw.replace("/embed/reporting/", "/reporting/", 1) if "/embed/reporting/" in raw else raw
    return embed_url, open_url


def pg_informes():
    ahora = datetime.now()
    a, b = st.columns([6, 1.5], vertical_alignment="center")
    with a:
        encabezado("Informes", "Panel ejecutivo interactivo conectado a Data Studio.")
    with b:
        st.download_button("Exportar informe", excel_informe(), icon=":material/download:", key="dl_informe",
                           file_name=f"informe_{ahora:%Y%m%d}.xlsx", use_container_width=True)

    with st.container(key="panel_looker"):
        panel_cab(
            "Panel Ejecutivo · Data Studio",
            "Visualización interactiva sincronizada con los datos de Analítica Soluciones.",
        )
        if "looker_url_input" not in ss:
            ss["looker_url_input"] = ss.get("looker_url_custom") or str(st.secrets.get("LOOKER_DASHBOARD_URL", "")).strip()

        u1, u2, u3 = st.columns([5.2, 1.4, 1.6], vertical_alignment="bottom")
        with u1:
            url_ingresada = st.text_input(
                "URL del informe (Data Studio / Looker Studio)",
                key="looker_url_input",
                placeholder="https://lookerstudio.google.com/reporting/...",
            )
        with u2:
            if st.button("Actualizar URL", type="primary", icon=":material/refresh:", key="btn_act_looker", use_container_width=True):
                ss["looker_url_custom"] = _a_texto(url_ingresada)
                st.rerun()

        url_activa = _a_texto(url_ingresada) or _a_texto(ss.get("looker_url_custom")) or str(st.secrets.get("LOOKER_DASHBOARD_URL", "")).strip()
        embed_url, open_url = _normalizar_url_looker(url_activa)
        with u3:
            if open_url:
                st.link_button("Abrir en pestaña", open_url, icon=":material/open_in_new:", use_container_width=True)

        if embed_url:
            components.iframe(
                src=embed_url,
                height=780,
                scrolling=False,
            )
        elif url_activa:
            st.warning("Ingresa una URL válida que comience con http:// o https://.")
        else:
            st.info("No se ha configurado aún la URL del informe de Data Studio.")
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  PORTAL DEL CLIENTE
# ══════════════════════════════════════════════════════════════════════
def cabecera_cliente():
    u = ss["usuario"]
    a, b, c, d = st.columns([4.4, 1.3, 1.3, 1.6], vertical_alignment="center")
    with a:
        md(f'<div class="cli-head">{logo_html(48)}<span class="marca-t">Analitica Soluciones</span></div>')
    b.button("Inicio", key="cl_nav_inicio", on_click=ir, args=("cliente_inicio",), use_container_width=True,
             type="primary" if ss["pantalla"] == "cliente_inicio" else "secondary")
    c.button("Mi perfil", key="cl_nav_perfil", on_click=ir, args=("cliente_perfil",), use_container_width=True,
             type="primary" if ss["pantalla"] == "cliente_perfil" else "secondary")
    d.button("Cerrar sesión", key="cl_logout", icon=":material/logout:", on_click=cerrar_sesion, use_container_width=True)
    return u


def datos_cliente():
    u = ss["usuario"]
    idc = entero(u.get("id_cliente"))
    p = consulta("proyecto", "id_cliente", [idc] if idc is not None else []).copy()
    ids = [entero(x) for x in p["id_proyecto"]]
    pe = consulta("proyecto_etapa", "id_proyecto", ids)
    etapas_id, _ = mapa_etapas()

    estados_norm = []
    etapas_act = []
    avances = []
    pres_reconocidos = []
    pct_reconocidos = []

    for r in p.to_dict("records"):
        idp = entero(r["id_proyecto"])
        est = norm_estado(r["estado_proyecto"])
        et_nom, av_et, hist = avance_por_etapa(idp, est, pe, etapas_id)
        max_ord = int(hist["orden"].max()) if not hist.empty else 0
        if max_ord >= len(ETAPAS_PROYECTO) or est == ESTADO_TERMINADO:
            est = ESTADO_TERMINADO
            av_et = 100.0
        elif (max_ord >= 1 or av_et > 0) and est == ESTADO_POR_INICIAR:
            est = ESTADO_EN_CURSO

        pres_base = float(pd.to_numeric(r.get("presupuesto"), errors="coerce") or 0.0)
        m_rec, frac_rec = presupuesto_reconocido_proyecto(pres_base, est, pe, etapas_id, idp)

        estados_norm.append(est)
        etapas_act.append(et_nom)
        avances.append(av_et)
        pres_reconocidos.append(m_rec)
        pct_reconocidos.append(frac_rec * 100.0)

    p["estado"] = estados_norm
    p["etapa_actual"] = etapas_act
    p["avance"] = avances
    p["presupuesto_n"] = pd.to_numeric(p["presupuesto"], errors="coerce").fillna(0)
    p["presupuesto_reconocido"] = pres_reconocidos
    p["pct_reconocido"] = pct_reconocidos
    p["cliente"] = limpio(u.get("nombre_empresa")) or limpio(u.get("nombre_cliente")) or ""
    return p, pe, etapas_id


def enviar_mensaje_contacto(
    id_cliente: int | None,
    id_proyecto: int | None,
    nombre_remitente: str,
    correo_remitente: str,
    proy_nom: str | None,
    asunto_txt: str,
    mensaje_txt: str,
) -> tuple[bool, str, str | None]:
    destino = (
        str(st.secrets.get("ADMIN_EMAIL", "")).strip()
        or CORREO_CONTACTO_DEFAULT
    )
    asunto_completo = f"Contacto de {nombre_remitente} · {asunto_txt}" + (f" ({proy_nom})" if proy_nom else "")
    cuerpo_plano = (
        f"De: {nombre_remitente} ({correo_remitente})\n"
        f"Proyecto: {proy_nom or 'General'}\n\n"
        f"{mensaje_txt}"
    )

    enviado_correo = False
    error_correo = ""

    api_key = str(st.secrets.get("RESEND_API_KEY", "")).strip()
    remitente_from = str(
        st.secrets.get("RESEND_FROM", "") or "Portal Contacto <onboarding@resend.dev>"
    ).strip()

    if not api_key:
        error_correo = "Falta configurar RESEND_API_KEY en secrets.toml."
    else:
        try:
            payload = json.dumps({
                "from": remitente_from,
                "to": [destino],
                "reply_to": correo_remitente,
                "subject": asunto_completo,
                "text": cuerpo_plano,
            }).encode("utf-8")

            req = urllib.request.Request(
                "https://api.resend.com/emails",
                data=payload,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "AnaliticaSolucionesPortal/1.0",
                    "Accept": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                if 200 <= resp.status < 300:
                    enviado_correo = True
        except urllib.error.HTTPError as e:
            cuerpo_err = e.read().decode("utf-8", errors="ignore")
            error_correo = f"Resend ({e.code}): {cuerpo_err or e.reason}"
        except Exception as e:  # noqa: BLE001
            error_correo = str(e)

    try:
        sb().table("mensaje_contacto").insert({
            "id_cliente": id_cliente,
            "id_proyecto": id_proyecto,
            "asunto": asunto_txt,
            "mensaje": mensaje_txt,
            "estado_envio": "Enviado" if enviado_correo else "Guardado",
        }).execute()
        invalidar()
    except Exception:  # noqa: BLE001
        pass

    if enviado_correo:
        return True, f"Correo enviado correctamente a {destino}.", None
    if error_correo:
        return False, f"El mensaje quedó guardado, pero no se pudo despachar el correo: {error_correo}", None
    return True, "Mensaje guardado en el sistema.", None


def pg_cliente_inicio():
    u = cabecera_cliente()
    p, pe, etapas_id = datos_cliente()
    nombre = (_a_texto(u.get("nombre_cliente"))).split(" ")[0]
    encabezado(f"Hola, {nombre}" if nombre else "Hola", "Aquí puedes consultar tus proyectos y avances.")

    n = {e: int((p["estado"] == e).sum()) for e in ESTADOS_FORM}
    avance_prom = float(p["avance"].mean()) if len(p) else 0.0

    md(
        '<div class="kpis">'
        + kpi("Mis proyectos", str(len(p)), "Proyectos asociados a tu cuenta", True)
        + kpi("En curso", str(n[ESTADO_EN_CURSO]), "Con trabajo activo")
        + kpi("Terminado", str(n[ESTADO_TERMINADO]), "Proyectos entregados")
        + kpi("Avance promedio", f"{avance_prom:.0f} %", "Avance global por etapas")
        + "</div>"
    )

    with st.container(key="panel_cli_proy"):
        panel_cab("Mis proyectos", "Estado y avance de cada uno de tus proyectos.")
        lista_proyectos(p.sort_values("fecha_inicio", ascending=False, na_position="last"))
        for r in p.to_dict("records"):
            idp = entero(r["id_proyecto"])
            et_nom, av_val, hist_et = avance_por_etapa(idp, r["estado"], pe, etapas_id)
            fechas_et: dict[int, str] = {}
            for hr in hist_et.to_dict("records"):
                oi = entero(hr.get("orden"))
                if oi is not None:
                    fechas_et[oi] = fecha_txt(hr.get("fecha_etapa"))

            with st.expander(f'{r["nombre_proyecto"]} · Etapa: {et_nom} ({av_val:.0f} %)', expanded=True):
                md(
                    f'<div class="ctx" style="line-height:1.8;margin-bottom:10px">'
                    f'<b>Etapa actual:</b> {esc(et_nom)} · <b>Avance:</b> {av_val:.0f} % · '
                    f'<b>Entrega estimada:</b> {fecha_txt(r["fecha_termino_estimada"])}</div>'
                )
                with st.container(key=f"etapas_fila_cli_{idp}"):
                    cols_et = st.columns(len(ETAPAS_PROYECTO), gap="small")
                    for col_e, (ord_i, nom_e) in zip(cols_et, ETAPAS_PROYECTO):
                        hecha = ord_i in fechas_et or r["estado"] == ESTADO_TERMINADO
                        es_act = nom_e.lower() == et_nom.lower()
                        cls_t = "etapa-tile actual" if es_act else "etapa-tile"
                        cls_c = "et-chk done" if hecha else "et-chk pend"
                        marca = "✓" if hecha else str(ord_i)
                        f_lbl = fechas_et.get(ord_i, "Completada" if hecha else "Pendiente")
                        with col_e:
                            md(
                                f'<div class="{cls_t}">'
                                f'<div class="et-top"><span class="{cls_c}">{marca}</span><span>{esc(nom_e)}</span></div>'
                                f'<div class="et-sub">{esc(f_lbl)}</div></div>'
                            )

                et_elegida = st.selectbox(
                    "Detalle de etapa",
                    options=[x[1] for x in ETAPAS_PROYECTO],
                    index=max(0, next((i for i, (_, n) in enumerate(ETAPAS_PROYECTO) if n.lower() == et_nom.lower()), 0)),
                    key=f"cli_sel_etapa_{idp}",
                )
                ord_elegido = next((o for o, n in ETAPAS_PROYECTO if n == et_elegida), 1)
                estado_et = fechas_et.get(ord_elegido)
                if estado_et:
                    md(f'<div class="aviso">{svg("check", 16)}<b>{esc(et_elegida)}</b>: completada el {esc(estado_et)}.</div>')
                elif r["estado"] == ESTADO_TERMINADO:
                    md(f'<div class="aviso">{svg("check", 16)}<b>{esc(et_elegida)}</b>: proyecto terminado.</div>')
                else:
                    md(f'<div class="aviso">{svg("info", 16)}<b>{esc(et_elegida)}</b>: etapa pendiente por registrar.</div>')

    with st.container(key="panel_cli_contacto"):
        panel_cab(
            "Contacto",
            "Envía un mensaje directo al administrador sobre tu cuenta o proyecto.",
        )
        opts_proy = {entero(r["id_proyecto"]): limpio(r["nombre_proyecto"]) for r in p.to_dict("records") if entero(r["id_proyecto"]) is not None}
        nombre_default = _a_texto(u.get("nombre_cliente"))
        correo_default = _a_texto(u.get("correo_cliente"))

        with st.form("contacto", clear_on_submit=True):
            c_n, c_c = st.columns(2)
            nombre_f = c_n.text_input("Nombre", value=nombre_default)
            correo_f = c_c.text_input("Tu correo", value=correo_default)
            sel_p = st.selectbox(
                "Proyecto relacionado (opcional)",
                options=[None] + list(opts_proy.keys()),
                format_func=lambda x: "General" if x is None else opts_proy.get(x, str(x)),
            )
            asunto_f = st.text_input("Asunto", placeholder="Ej: Consulta sobre avance o reunión")
            mensaje_f = st.text_area("Mensaje", height=88)
            enviar = st.form_submit_button("Enviar", type="primary", icon=":material/send:")

        if enviar:
            if not (nombre_f or "").strip() or not valida_correo(correo_f) or not (mensaje_f or "").strip():
                st.error("Completa tu nombre, un correo válido y el mensaje antes de enviar.")
            else:
                proy_nom = opts_proy.get(entero(sel_p)) if sel_p is not None else None
                asunto_txt = (asunto_f or "").strip() or "Consulta desde portal"
                _, msg_envio, mailto_link = enviar_mensaje_contacto(
                    id_cliente=entero(u.get("id_cliente")),
                    id_proyecto=entero(sel_p),
                    nombre_remitente=nombre_f.strip(),
                    correo_remitente=correo_f.strip(),
                    proy_nom=proy_nom,
                    asunto_txt=asunto_txt,
                    mensaje_txt=mensaje_f.strip(),
                )
                st.success(msg_envio)
                if mailto_link:
                    st.link_button("Abrir en tu aplicación de correo", mailto_link, icon=":material/mail:")
    pie_admin()


def guardar_perfil():
    s = ss
    u = s["usuario"]
    err: dict[str, str] = {}
    if not (s.get("pf_nombre") or "").strip():
        err["pf_nombre"] = "Ingresa tu nombre."
    if not valida_correo(s.get("pf_correo", "")):
        err["pf_correo"] = "Ingresa un correo electrónico válido."
    tel_norm = None
    tel_raw = (s.get("pf_tel") or "").strip()
    if tel_raw:
        tel_norm = normalizar_telefono_cl(tel_raw)
        if not tel_norm:
            err["pf_tel"] = "Ingresa un teléfono chileno válido (Ej: +56 9 1234 5678)."
        elif telefono_asignado_a_otro_cliente(tel_norm, id_cliente_actual=entero(u.get("id_cliente"))):
            err["pf_tel"] = "Este teléfono ya está asignado a otro cliente."
    s["errores"] = err
    if err:
        s["resultado_pf"] = None
        return
    cambios = {
        "nombre_cliente": s["pf_nombre"].strip(),
        "correo_cliente": s["pf_correo"].strip(),
        "telefono_cliente": tel_norm,
        "nombre_empresa": (s.get("pf_empresa") or "").strip() or None,
        "region_cliente": s.get("pf_region"),
        "comuna_cliente": s.get("pf_comuna"),
    }
    try:
        sb().table("cliente").update(cambios).eq("id_cliente", entero(u["id_cliente"])).execute()
        s["usuario"] = {**u, **cambios}
        if tel_norm:
            s["pf_tel"] = tel_norm
        invalidar()
        s["resultado_pf"] = ("ok", "Tus datos se guardaron correctamente.")
    except Exception as e:  # noqa: BLE001
        s["resultado_pf"] = ("error", f"No se pudieron guardar tus datos: {e}")


def al_cambiar_region_perfil():
    ss["pf_comuna"] = None


def pg_cliente_perfil():
    u = cabecera_cliente()
    err = ss.setdefault("errores", {})
    res = ss.get("resultado_pf")
    st.markdown(css_errores(err), unsafe_allow_html=True)

    if err:
        banner("Mi perfil", "Revisa los campos nuevamente: hay datos incorrectos o campos sin completar.", "error")
    elif res:
        banner("Mi perfil", res[1], "ok" if res[0] == "ok" else "error")
    else:
        banner("Mi perfil", "Mantén tus datos de contacto actualizados.")

    iniciales = {
        "pf_nombre": u.get("nombre_cliente"),
        "pf_correo": u.get("correo_cliente"),
        "pf_tel": u.get("telefono_cliente"),
        "pf_empresa": u.get("nombre_empresa"),
        "pf_region": u.get("region_cliente"),
        "pf_comuna": u.get("comuna_cliente"),
    }
    for k, v in iniciales.items():
        if k not in ss:
            ss[k] = limpio(v) or ("" if k not in ("pf_region", "pf_comuna") else None)
    if ss.get("pf_region") not in REGIONES:
        ss["pf_region"] = None

    with st.container(key="panel_perfil"):
        rut_pf = limpio(u.get("rut")) or str(entero(u.get("id_cliente")) or "—")
        tipo_lbl = "Empresa" if limpio(u.get("nombre_empresa")) else "Particular"
        md(f'<div class="form-head"><div><div class="form-title">Datos personales</div>'
           f'<div class="form-sub">RUT de acceso: <b>{esc(rut_pf)}</b> · {tipo_lbl}</div></div>'
           '<div class="form-req">* Campos obligatorios</div></div>')
        a, b = st.columns(2)
        with a:
            st.text_input("Nombre *", key="pf_nombre")
            mensaje_error("pf_nombre")
        with b:
            st.text_input("Correo electrónico *", key="pf_correo")
            mensaje_error("pf_correo")
        a, b = st.columns(2)
        with a:
            st.text_input("Teléfono", key="pf_tel")
            mensaje_error("pf_tel")
        with b:
            st.text_input("Nombre de la empresa (opcional)", key="pf_empresa")
        a, b = st.columns(2)
        with a:
            reg_pf = st.selectbox(
                "Región", REGIONES, key="pf_region", index=None,
                placeholder="Selecciona una región", on_change=al_cambiar_region_perfil,
            )
        with b:
            com_pf_opts = COMUNAS_POR_REGION.get(reg_pf, []) if reg_pf else []
            if ss.get("pf_comuna") not in com_pf_opts:
                ss["pf_comuna"] = None
            st.selectbox(
                "Comuna", com_pf_opts, key="pf_comuna", index=None,
                placeholder="Selecciona una comuna" if reg_pf else "Selecciona una región primero",
                disabled=not bool(reg_pf),
            )
        h, b1 = st.columns([8.2, 1.8], vertical_alignment="center")
        with h:
            md('<div class="form-hint">Los cambios se reflejan de inmediato en tu cuenta.</div>')
        with b1:
            st.button("Guardar cambios", type="primary", icon=":material/check:",
                      use_container_width=True, on_click=guardar_perfil)
    pie_admin()


# ══════════════════════════════════════════════════════════════════════
#  ENRUTADOR PRINCIPAL
# ══════════════════════════════════════════════════════════════════════
st.markdown(CSS, unsafe_allow_html=True)
desactivar_traduccion_navegador()

pantalla = ss["pantalla"]
rol = ss["rol"]

if rol == "admin" and ss.get("usuario"):
    if pantalla not in PAGINAS_ADMIN:
        pantalla = ss["pantalla"] = "dashboard"
    sidebar_admin()
    {
        "dashboard": pg_dashboard,
        "registrar": pg_registrar,
        "planillas": pg_planillas,
        "proyectos": pg_proyectos,
        "clientes": pg_clientes,
        "tutorias": pg_tutorias,
        "personal": pg_personal,
        "calendario": pg_calendario,
        "informes": pg_informes,
    }[pantalla]()
    avisos_db()
elif rol == "cliente" and ss.get("usuario"):
    if pantalla not in PAGINAS_CLIENTE:
        pantalla = ss["pantalla"] = "cliente_inicio"
    (pg_cliente_perfil if pantalla == "cliente_perfil" else pg_cliente_inicio)()
    avisos_db()
else:
    if pantalla == "login_admin":
        pg_login("admin")
    elif pantalla == "login_cliente":
        pg_login("cliente")
    else:
        pg_inicio()