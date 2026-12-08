import base64
import calendar
from datetime import date, datetime, time, timedelta
from email.message import EmailMessage
import html
import io
import json
from pathlib import Path
import re
import smtplib
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client

# ══════════════════════════════════════════════════════════════════════
#  CONFIGURACIÓN Y CONSTANTES
# ══════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Analitica Soluciones",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

ZONA_CL = ZoneInfo("America/Santiago")
LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

ESTADO_EN_CURSO = "en curso"
ESTADO_TERMINADO = "terminado"
ESTADO_POR_INICIAR = "por iniciar"
ESTADOS_FORM = [ESTADO_EN_CURSO, ESTADO_TERMINADO, ESTADO_POR_INICIAR]
ETIQUETA_ESTADO = {
    ESTADO_EN_CURSO: "En curso",
    ESTADO_TERMINADO: "Terminado",
    ESTADO_POR_INICIAR: "Por iniciar",
}

TIPOS_PROYECTO = [
    "Aplicación web",
    "Aplicación móvil",
    "Automatización",
    "Análisis de datos / BI",
    "Integración / API",
    "Continuidad",
    "Otro",
]
PRIORIDADES = ["Alta", "Media", "Baja"]
ESCALA_1_5 = [1, 2, 3, 4, 5]
TIPOS_BLOQUEO = ["Vacaciones", "Trámite", "Reunión", "Salud", "Personal", "Otro"]

ETAPAS_PROYECTO = [
    (1, "Entrevista"),
    (2, "Informe/bitácora"),
    (3, "Desarrollo"),
    (4, "MVP"),
    (5, "Prueba 15 días"),
    (6, "Ajustes"),
    (7, "Despliegue"),
]

DIAS_SEMANA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
DIAS_MAP_1_7 = {"Lun": 1, "Mar": 2, "Mié": 3, "Jue": 4, "Vie": 5, "Sáb": 6, "Dom": 7}
NUM_A_DIA = {1: "Lun", 2: "Mar", 3: "Mié", 4: "Jue", 5: "Vie", 6: "Sáb", 7: "Dom", 0: "Dom"}

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

REGIONES = [
    "Arica y Parinacota",
    "Tarapacá",
    "Antofagasta",
    "Atacama",
    "Coquimbo",
    "Valparaíso",
    "Metropolitana de Santiago",
    "Libertador General Bernardo O'Higgins",
    "Maule",
    "Ñuble",
    "Biobío",
    "La Araucanía",
    "Los Ríos",
    "Los Lagos",
    "Aysén del General Carlos Ibáñez del Campo",
    "Magallanes y de la Antártica Chilena",
]

COMUNAS_POR_REGION = {
    "Arica y Parinacota": ["Arica", "Camarones", "Putre", "General Lagos"],
    "Tarapacá": ["Iquique", "Alto Hospicio", "Pozo Almonte", "Camiña", "Colchane", "Huara", "Pica"],
    "Antofagasta": ["Antofagasta", "Mejillones", "Sierra Gorda", "Taltal", "Calama", "Ollagüe", "San Pedro de Atacama", "Tocopilla", "María Elena"],
    "Atacama": ["Copiapó", "Caldera", "Tierra Amarilla", "Chañaral", "Diego de Almagro", "Vallenar", "Alto del Carmen", "Freirina", "Huasco"],
    "Coquimbo": ["La Serena", "Coquimbo", "Andacollo", "La Higuera", "Paiguano", "Vicuña", "Illapel", "Canela", "Los Vilos", "Salamanca", "Ovalle", "Combarbalá", "Monte Patria", "Punitaqui", "Río Hurtado"],
    "Valparaíso": ["Valparaíso", "Casablanca", "Concón", "Juan Fernández", "Puchuncaví", "Quintero", "Viña del Mar", "Isla de Pascua", "Los Andes", "Calle Larga", "Rinconada", "San Esteban", "La Ligua", "Cabildo", "Papudo", "Petorca", "Zapallar", "Quillota", "Calera", "Hijuelas", "La Cruz", "Nogales", "San Antonio", "Algarrobo", "Cartagena", "El Quisco", "El Tabo", "Santo Domingo", "San Felipe", "Catemu", "Llaillay", "Panquehue", "Putaendo", "Santa María", "Quilpué", "Limache", "Olmué", "Villa Alemana"],
    "Metropolitana de Santiago": ["Santiago", "Cerrillos", "Cerro Navia", "Conchalí", "El Bosque", "Estación Central", "Huechuraba", "Independencia", "La Cisterna", "La Florida", "La Granja", "La Pintana", "La Reina", "Las Condes", "Lo Barnechea", "Lo Espejo", "Lo Prado", "Macul", "Maipú", "Ñuñoa", "Pedro Aguirre Cerda", "Peñalolén", "Providencia", "Pudahuel", "Quilicura", "Quinta Normal", "Recoleta", "Renca", "San Joaquín", "San Miguel", "San Ramón", "Vitacura", "Puente Alto", "Pirque", "San José de Maipo", "Colina", "Lampa", "Tiltil", "San Bernardo", "Buin", "Calera de Tango", "Paine", "Melipilla", "Alhué", "Curacaví", "María Pinto", "San Pedro", "Talagante", "El Monte", "Isla de Maipo", "Padre Hurtado", "Peñaflor"],
    "Libertador General Bernardo O'Higgins": ["Rancagua", "Codegua", "Coinco", "Coltauco", "Doñihue", "Graneros", "Las Cabras", "Machalí", "Malloa", "Mostazal", "Olivar", "Peumo", "Pichidegua", "Quinta de Tilcoco", "Rengo", "Requínoa", "San Vicente", "Pichilemu", "La Estrella", "Litueche", "Marchihue", "Navidad", "Paredones", "San Fernando", "Chépica", "Chimbarongo", "Lolol", "Nancagua", "Palmilla", "Peralillo", "Placilla", "Pumanque", "Santa Cruz"],
    "Maule": ["Talca", "Constitución", "Curepto", "Empedrado", "Maule", "Pelarco", "Pencahue", "Río Claro", "San Clemente", "San Rafael", "Cauquenes", "Chanco", "Pelluhue", "Curicó", "Hualañé", "Licantén", "Molina", "Rauco", "Romeral", "Sagrada Familia", "Teno", "Vichuquén", "Linares", "Colbún", "Longaví", "Parral", "Retiro", "San Javier", "Villa Alegre", "Yerbas Buenas"],
    "Ñuble": ["Chillán", "Bulnes", "Chillán Viejo", "El Carmen", "Pemuco", "Pinto", "Quillón", "San Ignacio", "Yungay", "Quirihue", "Cobquecura", "Coelemu", "Ninhue", "Portezuelo", "Ránquil", "Treguaco", "San Carlos", "Coihueco", "Ñiquén", "San Fabián", "San Nicolás"],
    "Biobío": ["Concepción", "Coronel", "Chiguayante", "Florida", "Hualqui", "Lota", "Penco", "San Pedro de la Paz", "Santa Juana", "Talcahuano", "Tomé", "Hualpén", "Lebu", "Arauco", "Cañete", "Contulmo", "Curanilahue", "Los Álamos", "Tirúa", "Los Ángeles", "Antuco", "Cabrero", "Laja", "Mulchén", "Nacimiento", "Negrete", "Quilaco", "Quilleco", "San Rosendo", "Santa Bárbara", "Tucapel", "Yumbel", "Alto Biobío"],
    "La Araucanía": ["Temuco", "Carahue", "Cunco", "Curarrehue", "Freire", "Galvarino", "Gorbea", "Lautaro", "Loncoche", "Melipeuco", "Nueva Imperial", "Padre las Casas", "Perquenco", "Pitrufquén", "Pucón", "Saavedra", "Teodoro Schmidt", "Toltén", "Vilcún", "Villarrica", "Cholchol", "Angol", "Collipulli", "Curacautín", "Ercilla", "Lonquimay", "Los Sauces", "Lumaco", "Purén", "Renaico", "Traiguén", "Victoria"],
    "Los Ríos": ["Valdivia", "Corral", "Lanco", "Los Lagos", "Máfil", "Mariquina", "Paillaco", "Panguipulli", "La Unión", "Futrono", "Lago Ranco", "Río Bueno"],
    "Los Lagos": ["Puerto Montt", "Calbuco", "Cochamó", "Fresia", "Frutillar", "Los Muermos", "Llanquihue", "Maullín", "Puerto Varas", "Castro", "Ancud", "Chonchi", "Curaco de Vélez", "Dalcahue", "Puqueldón", "Queilén", "Quellón", "Quemchi", "Quinchao", "Osorno", "Puerto Octay", "Purranque", "Puyehue", "Río Negro", "San Juan de la Costa", "San Pablo", "Chaitén", "Futaleufú", "Hualaihué", "Palena"],
    "Aysén del General Carlos Ibáñez del Campo": ["Coyhaique", "Lago Verde", "Aysén", "Cisnes", "Guaitecas", "Cochrane", "O'Higgins", "Tortel", "Chile Chico", "Río Ibáñez"],
    "Magallanes y de la Antártica Chilena": ["Punta Arenas", "Laguna Blanca", "Río Verde", "San Gregorio", "Cabo de Hornos", "Antártica", "Porvenir", "Primavera", "Timaukel", "Natales", "Torres del Paine"],
}

C_EN_CURSO = "#16a34a"
C_TERMINADO = "#0284c7"
C_POR_INICIAR = "#d97706"
COLOR_ESTADO = {
    ESTADO_EN_CURSO: C_EN_CURSO,
    ESTADO_TERMINADO: C_TERMINADO,
    ESTADO_POR_INICIAR: C_POR_INICIAR,
}

PAGINAS_ADMIN = {
    "dashboard", "registrar", "planillas", "proyectos",
    "clientes", "tutorias", "personal", "calendario", "informes",
}
PAGINAS_CLIENTE = {"cliente_inicio", "cliente_perfil"}

ss = st.session_state
ss.setdefault("pantalla", "inicio")
ss.setdefault("rol", None)
ss.setdefault("usuario", None)
ss.setdefault("errores_db", [])

# ══════════════════════════════════════════════════════════════════════
#  ESTILOS CSS Y CONFIGURACIÓN DE IDIOMA (EVITAR TRADUCCIÓN AUTOMÁTICA)
# ══════════════════════════════════════════════════════════════════════
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root {
  --bg: #f8fafc;
  --surface: #ffffff;
  --border: #e2e8f0;
  --text: #0f172a;
  --muted: #64748b;
  --primary: #0f172a;
  --accent: #0284c7;
}
html, body, [class*="css"] {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  color: var(--text);
}
.stApp { background-color: var(--bg); }
header[data-testid="stHeader"] { background: transparent; }
section[data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid var(--border); }
div[class*="st-key-panel_"] {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 20px 22px;
  margin-bottom: 18px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
}
.hdr { margin-bottom: 18px; }
.hdr h1 { font-size: 26px; font-weight: 700; margin: 0 0 4px 0; color: var(--text); letter-spacing: -0.02em; }
.hdr p { font-size: 14px; color: var(--muted); margin: 0; }
.panel-cab { margin-bottom: 14px; }
.panel-cab h3 { font-size: 16px; font-weight: 600; margin: 0 0 2px 0; color: var(--text); }
.panel-cab p { font-size: 13px; color: var(--muted); margin: 0; }
.sec-t { font-size: 16px; font-weight: 600; margin: 14px 0 10px 0; color: var(--text); }
.ctx { font-size: 13px; color: var(--muted); }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px; }
.kpi { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 16px 18px; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03); }
.kpi.dest { border-left: 4px solid var(--accent); }
.kpi .kl { font-size: 12px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }
.kpi .kv { font-size: 26px; font-weight: 700; color: var(--text); margin: 6px 0 4px 0; }
.kpi .ks { font-size: 12px; color: var(--muted); }
.tres { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 10px; }
.mini { background: #f8fafc; border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }
.mini .l { font-size: 12px; color: var(--muted); margin-bottom: 4px; }
.mini .v { font-size: 18px; font-weight: 700; color: var(--text); }
.badge { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; line-height: 1.4; }
.b-curso { background: #dcfce7; color: #166534; }
.b-term { background: #e0f2fe; color: #075985; }
.b-inic { background: #fef3c7; color: #92400e; }
.b-alta { background: #fee2e2; color: #991b1b; }
.b-media { background: #fef3c7; color: #92400e; }
.b-baja { background: #f1f5f9; color: #475569; }
.b-emp { background: #ede9fe; color: #5b21b6; }
.b-part { background: #f1f5f9; color: #334155; }
.barra { width: 100%; height: 7px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }
.barra i { display: block; height: 100%; background: var(--accent); border-radius: 999px; }
.lista { width: 100%; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; font-size: 13px; }
.fila { display: grid; align-items: center; padding: 11px 14px; border-bottom: 1px solid var(--border); gap: 10px; }
.fila:last-child { border-bottom: none; }
.fila.cab { background: #f8fafc; font-weight: 600; color: var(--muted); font-size: 12px; }
.cols-proy { grid-template-columns: 2.2fr 1.4fr 1fr 1.1fr 1.1fr 1.2fr; }
.cols-cli { grid-template-columns: 1.1fr 1.8fr 0.9fr 1.8fr 1.4fr 0.7fr; }
.nom { font-weight: 600; color: var(--text); }
.sub { font-size: 12px; color: var(--muted); }

/* 7 etapas estrictamente en una sola fila (1..7) */
div[class*="st-key-etapas_fila_"] > div,
div[class*="st-key-etapas_fila_"] [data-testid="stHorizontalBlock"] {
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  gap: 6px !important;
  align-items: stretch !important;
  width: 100% !important;
  overflow-x: auto !important;
}
div[class*="st-key-etapas_fila_"] [data-testid="column"],
div[class*="st-key-etapas_fila_"] [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  min-width: 0 !important;
  max-width: none !important;
  width: auto !important;
}
div[class*="st-key-etapas_fila_"] button {
  padding-left: 4px !important;
  padding-right: 4px !important;
  font-size: 11px !important;
  white-space: nowrap !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
}
.etapa-tile {
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 8px 6px;
  background: #ffffff;
  margin-bottom: 6px;
  min-height: 68px;
}
.etapa-tile.actual { border: 1.5px solid #0f172a; background: #f1f5f9; }
.et-top { display: flex; align-items: center; gap: 5px; font-size: 11.5px; font-weight: 600; color: var(--text); line-height: 1.2; }
.et-top > span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.et-chk { display: inline-flex; align-items: center; justify-content: center; width: 16px; height: 16px; min-width: 16px; border-radius: 4px; font-size: 10.5px; font-weight: 700; }
.et-chk.done { background: #334155; color: #ffffff; }
.et-chk.curr { border: 1.5px solid #334155; background: #ffffff; color: #334155; }
.et-chk.pend { border: 1.5px solid #cbd5e1; background: #ffffff; color: #94a3b8; }
.et-sub { font-size: 10.5px; color: var(--muted); margin-top: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.proy-card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 12px; }
.proy-code { display: inline-block; background: #f1f5f9; color: #475569; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 6px; margin-right: 8px; }
.proy-title { font-size: 16px; font-weight: 700; color: var(--text); }
.proy-sub { font-size: 12.5px; color: var(--muted); margin-top: 3px; }
.proy-meta { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; padding: 12px 0; border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); margin-bottom: 12px; }
.proy-meta .ml { font-size: 11.5px; color: var(--muted); margin-bottom: 2px; }
.proy-meta .mv { font-size: 13.5px; font-weight: 600; color: var(--text); }
.proy-pres-box { background: #f8fafc; border: 1px solid var(--border); border-radius: 10px; padding: 10px 14px; margin-bottom: 12px; }
.proy-pres-box .pl { font-size: 11.5px; color: var(--muted); }
.proy-pres-box .pv { font-size: 16px; font-weight: 700; color: var(--text); }
.etapas-bar { display: flex; justify-content: space-between; align-items: center; font-size: 13px; margin-bottom: 10px; }
.etapas-bar span { color: var(--muted); font-size: 12px; }
.form-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
.form-title { font-size: 16px; font-weight: 600; }
.form-sub { font-size: 13px; color: var(--muted); }
.form-req { font-size: 12px; color: #dc2626; font-weight: 500; }
.divisor { height: 1px; background: var(--border); margin: 16px 0; }
.sec-title { font-size: 15px; font-weight: 600; }
.sec-sub { font-size: 12.5px; color: var(--muted); margin-bottom: 10px; }
.ayuda { font-size: 12px; color: var(--muted); margin: 4px 0 8px 0; }
.msg-info { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
.form-hint { font-size: 12.5px; color: var(--muted); }
.err-txt { color: #dc2626; font-size: 12px; margin-top: -8px; margin-bottom: 8px; }
.aviso { display: flex; align-items: center; gap: 8px; background: #f0f9ff; border: 1px solid #bae6fd; color: #0369a1; padding: 10px 14px; border-radius: 10px; font-size: 13px; margin: 10px 0; }
.mes-t { text-align: center; font-size: 18px; font-weight: 700; }
.cal { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin: 14px 0; }
.dh { text-align: center; font-size: 12px; font-weight: 600; color: var(--muted); padding: 6px 0; }
.dc { min-height: 92px; background: #ffffff; border: 1px solid var(--border); border-radius: 10px; padding: 6px; }
.dc.fuera { background: #f8fafc; opacity: 0.55; }
.dc.hoy { border: 2px solid var(--accent); }
.dn { font-size: 12px; font-weight: 700; margin-bottom: 4px; color: var(--text); }
.ev { font-size: 11px; padding: 2px 6px; border-radius: 5px; margin-bottom: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ev-prog { background: #e0f2fe; color: #0369a1; }
.ev-real { background: #dcfce7; color: #166534; }
.ev-ent { background: #fef3c7; color: #92400e; }
.ev-canc { background: #fee2e2; color: #991b1b; }
.bloque-dia-card { display: flex; justify-content: space-between; align-items: center; background: #ffffff; border: 1px solid var(--border); border-radius: 10px; padding: 10px 14px; margin-bottom: 6px; font-size: 13px; }
.bloque-dia-card.hecho { background: #f0fdf4; border-color: #bbf7d0; }
.chip { display: inline-block; background: #e2e8f0; color: #334155; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
.nota-pie { font-size: 12px; color: var(--muted); margin-top: 10px; }
.hero-box { background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #ffffff; border-radius: 18px; padding: 36px 40px; margin-bottom: 22px; }
.hero-box h1 { font-size: 30px; font-weight: 700; margin: 10px 0 8px 0; color: #ffffff; }
.hero-box p { font-size: 15px; color: #cbd5e1; max-width: 680px; margin: 0; line-height: 1.6; }
.cli-head { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
.marca-t { font-size: 18px; font-weight: 700; color: var(--text); }
.pie { text-align: center; font-size: 12px; color: var(--muted); margin-top: 28px; padding-top: 14px; border-top: 1px solid var(--border); }
</style>
"""

def bloquear_traduccion_navegador():
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            doc.documentElement.lang = 'es';
            doc.documentElement.setAttribute('translate', 'no');
            doc.documentElement.classList.add('notranslate');
            if (!doc.querySelector('meta[name="google"][content="notranslate"]')) {
                const meta = doc.createElement('meta');
                meta.name = 'google';
                meta.content = 'notranslate';
                doc.head.appendChild(meta);
            }
        })();
        </script>
        """,
        height=0,
        width=0,
    )

# ══════════════════════════════════════════════════════════════════════
#  CONEXIÓN SUPABASE Y HELPERS DE DATOS
# ══════════════════════════════════════════════════════════════════════
@st.cache_resource
def sb():
    url = str(st.secrets["SUPABASE_URL"]).strip()
    key = str(st.secrets["SUPABASE_KEY"]).strip()
    return create_client(url, key)

def hoy_agenda() -> date:
    return datetime.now(ZONA_CL).date()

def limpio(val) -> str:
    if val is None:
        return ""
    if isinstance(val, float) and pd.isna(val):
        return ""
    s = str(val).strip()
    return "" if s.lower() in ("none", "nan", "nat") else s

def entero(val) -> int | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None

def esc(texto) -> str:
    return html.escape(str(texto or ""))

def md(html_str: str):
    st.markdown(html_str, unsafe_allow_html=True)

def ir(destino: str):
    ss["pantalla"] = destino
    ss["errores"] = {}

def cerrar_sesion():
    ss["rol"] = None
    ss["usuario"] = None
    ss["pantalla"] = "inicio"
    ss["errores"] = {}

def invalidar():
    st.cache_data.clear()

@st.cache_data(ttl=25, show_spinner=False)
def _consulta_cache(tabla: str, col_filtro: str | None = None, vals_tuple: tuple | None = None) -> pd.DataFrame:
    try:
        q = sb().table(tabla).select("*")
        if col_filtro and vals_tuple is not None:
            if len(vals_tuple) == 0:
                return pd.DataFrame()
            q = q.in_(col_filtro, list(vals_tuple))
        res = q.execute()
        return pd.DataFrame(res.data or [])
    except Exception as e:
        err_msg = f"No se pudo consultar la tabla '{tabla}': {e}"
        if err_msg not in ss.setdefault("errores_db", []):
            ss["errores_db"].append(err_msg)
        return pd.DataFrame()

def consulta(tabla: str, col_filtro: str | None = None, vals: list | None = None) -> pd.DataFrame:
    vt = tuple(v for v in vals if v is not None) if vals is not None else None
    df = _consulta_cache(tabla, col_filtro, vt)
    return df.copy()

def avisos_db():
    errs = ss.get("errores_db") or []
    if errs:
        with st.expander("Avisos de conexión con base de datos", expanded=False):
            for e in errs:
                st.caption(e)

# ══════════════════════════════════════════════════════════════════════
#  FORMATO, VALIDACIONES Y UI HELPERS
# ══════════════════════════════════════════════════════════════════════
def clp(valor) -> str:
    try:
        n = float(valor or 0)
    except (ValueError, TypeError):
        n = 0.0
    return "$" + f"{round(n):,}".replace(",", ".")

def fecha_txt(val) -> str:
    s = limpio(val)
    if not s:
        return "—"
    dt = pd.to_datetime(s, errors="coerce")
    if pd.isna(dt):
        return s[:10]
    return dt.strftime("%d/%m/%Y")

def fecha_corta_txt(val) -> str:
    s = limpio(val)
    if not s:
        return "Sin fecha"
    dt = pd.to_datetime(s, errors="coerce")
    if pd.isna(dt):
        return s[:10]
    mes_ab = MESES[dt.month - 1][:3]
    return f"{dt.day} {mes_ab} {dt.year}"

def hora_txt(val) -> str:
    s = limpio(val)
    return s[:5] if s else ""

def formato_rango_horario(hi: str, hf: str, fallback_todo_dia: bool = True) -> str:
    h1, h2 = hora_txt(hi), hora_txt(hf)
    if not h1 and not h2:
        return "Todo el día" if fallback_todo_dia else ""
    if h1 == "00:00" and h2 in ("00:00", "23:59"):
        return "Todo el día" if fallback_todo_dia else "00:00 - 23:59"
    return f"{h1} - {h2}" if (h1 and h2) else (h1 or h2)

def formato_rango_bloqueo(hi: str, hf: str) -> str:
    return formato_rango_horario(hi, hf, fallback_todo_dia=True)

def norm_estado(val) -> str:
    s = limpio(val).lower().replace("_", " ")
    if "termin" in s or "complet" in s or "finaliz" in s:
        return ESTADO_TERMINADO
    if "curso" in s or "progreso" in s or "activ" in s:
        return ESTADO_EN_CURSO
    return ESTADO_POR_INICIAR

def es_tipo(tipo_val, buscado: str) -> bool:
    return buscado.lower() in limpio(tipo_val).lower()

def parsear_rut_chileno(rut_raw: str | None) -> str | None:
    s = re.sub(r"[^0-9kK]", "", str(rut_raw or "")).upper()
    if len(s) < 2:
        return None
    cuerpo, dv = s[:-1], s[-1]
    if not cuerpo.isdigit():
        return None
    suma, mult = 0, 2
    for d in reversed(cuerpo):
        suma += int(d) * mult
        mult = 2 if mult == 7 else mult + 1
    resto = 11 - (suma % 11)
    dv_esp = "0" if resto == 11 else ("K" if resto == 10 else str(resto))
    if dv != dv_esp:
        return None
    cuerpo_fmt = f"{int(cuerpo):,}".replace(",", ".")
    return f"{cuerpo_fmt}-{dv}"

def valida_correo(correo: str) -> bool:
    s = (correo or "").strip()
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", s))

def valida_telefono(tel: str) -> bool:
    dig = re.sub(r"\D", "", str(tel or ""))
    return 8 <= len(dig) <= 15

def dias_presentes_en_rango(f_ini: date, f_fin: date) -> list[str]:
    if f_fin < f_ini:
        return []
    presentes: set[int] = set()
    delta = (f_fin - f_ini).days
    for i in range(min(delta + 1, 7)):
        presentes.add((f_ini + timedelta(days=i)).weekday())
    return [DIAS_SEMANA[i] for i in range(7) if i in presentes]

def logo_html(px: int = 44) -> str:
    if LOGO_PATH.exists():
        b64 = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
        return f'<img src="data:image/png;base64,{b64}" width="{px}" height="{px}" style="border-radius:10px;object-fit:contain"/>'
    return (
        f'<div style="width:{px}px;height:{px}px;border-radius:10px;background:#0284c7;'
        f'color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:700">AS</div>'
    )

def svg(nombre: str, size: int = 16) -> str:
    if nombre == "check":
        return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>'
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>'

def encabezado(titulo: str, subtitulo: str = ""):
    sub = f"<p>{esc(subtitulo)}</p>" if subtitulo else ""
    md(f'<div class="hdr"><h1>{esc(titulo)}</h1>{sub}</div>')

def panel_cab(titulo: str, subtitulo: str = ""):
    sub = f"<p>{esc(subtitulo)}</p>" if subtitulo else ""
    md(f'<div class="panel-cab"><h3>{esc(titulo)}</h3>{sub}</div>')

def banner(titulo: str, mensaje: str = "", tipo: str = "info"):
    encabezado(titulo)
    if mensaje:
        if tipo == "ok":
            st.success(mensaje)
        elif tipo == "error":
            st.error(mensaje)
        else:
            st.info(mensaje)

def kpi(label: str, valor: str, sub: str = "", destacado: bool = False) -> str:
    cls = "kpi dest" if destacado else "kpi"
    return (
        f'<div class="{cls}"><div class="kl">{esc(label)}</div>'
        f'<div class="kv">{esc(valor)}</div><div class="ks">{esc(sub)}</div></div>'
    )

def badge_estado(estado: str) -> str:
    e = norm_estado(estado)
    cls = "b-curso" if e == ESTADO_EN_CURSO else ("b-term" if e == ESTADO_TERMINADO else "b-inic")
    return f'<span class="badge {cls}">{esc(ETIQUETA_ESTADO.get(e, e))}</span>'

def badge_prioridad(prio: str) -> str:
    p = limpio(prio).lower()
    cls = "b-alta" if p == "alta" else ("b-media" if p == "media" else "b-baja")
    lbl = limpio(prio).capitalize() or "Media"
    return f'<span class="badge {cls}">{esc(lbl)}</span>'

def badge_tipo_cliente(tipo: str) -> str:
    cls = "b-emp" if tipo == "Empresa" else "b-part"
    return f'<span class="badge {cls}">{esc(tipo)}</span>'

def css_errores(err: dict) -> str:
    if not err:
        return ""
    reglas = [
        f'div[class*="st-key-{k}"] input, div[class*="st-key-{k}"] textarea {{ border-color: #dc2626 !important; }}'
        for k in err
    ]
    return "<style>" + "\n".join(reglas) + "</style>"

def mensaje_error(key: str):
    msg = (ss.get("errores") or {}).get(key)
    if msg:
        md(f'<div class="err-txt">{esc(msg)}</div>')

def selectbox_op(label: str, key: str, opciones, placeholder: str, formato=str, disabled: bool = False):
    opts = list(opciones.keys()) if isinstance(opciones, dict) else list(opciones)
    st.selectbox(
        label,
        options=opts,
        key=key,
        index=None,
        placeholder=placeholder,
        format_func=formato,
        disabled=disabled,
    )
    mensaje_error(key)

def tabs(key: str, opciones: list, etiquetas: dict) -> str:
    ss.setdefault(key, opciones[0])
    cols = st.columns(len(opciones))
    for c, op in zip(cols, opciones):
        activo = ss[key] == op
        if c.button(
            etiquetas.get(op, str(op)),
            key=f"{key}_{op}",
            type="primary" if activo else "secondary",
            use_container_width=True,
        ):
            ss[key] = op
            st.rerun()
    return ss[key]

def pie_admin():
    md('<div class="pie">Analitica Soluciones · Sistema de Gestión de Proyectos y Clientes</div>')

def donut(items: list[tuple[str, int, str]], total_txt: str, sub_txt: str):
    total = sum(v for _, v, _ in items)
    c1, c2 = st.columns([1.2, 2], vertical_alignment="center")
    with c1:
        if total <= 0:
            grad = "#e2e8f0 0% 100%"
        else:
            acc = 0.0
            partes = []
            for _, v, col in items:
                pct = (v / total) * 100.0
                partes.append(f"{col} {acc:.2f}% {acc + pct:.2f}%")
                acc += pct
            grad = ", ".join(partes)
        md(
            f'<div style="width:150px;height:150px;border-radius:50%;background:conic-gradient({grad});'
            f'display:flex;align-items:center;justify-content:center;margin:auto">'
            f'<div style="width:96px;height:96px;border-radius:50%;background:#fff;display:flex;flex-direction:column;'
            f'align-items:center;justify-content:center"><b style="font-size:20px">{esc(total_txt)}</b>'
            f'<span style="font-size:11px;color:#64748b">{esc(sub_txt)}</span></div></div>'
        )
    with c2:
        filas = ""
        for lbl, v, col in items:
            pct = (v / total * 100.0) if total > 0 else 0.0
            filas += (
                f'<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0;'
                f'border-bottom:1px solid #f1f5f9;font-size:13px">'
                f'<span><i style="display:inline-block;width:10px;height:10px;border-radius:50%;'
                f'background:{col};margin-right:8px"></i>{esc(lbl)}</span>'
                f'<b>{v} ({pct:.0f} %)</b></div>'
            )
        md(filas)

def barras(titulo: str, items: list[tuple[str, float, str]], max_val: float) -> str:
    m = max_val if max_val > 0 else 1.0
    out = f'<div style="margin-top:12px"><div style="font-size:13px;font-weight:600;margin-bottom:8px">{esc(titulo)}</div>'
    for lbl, val, col in items:
        pct = min(100.0, (val / m) * 100.0)
        out += (
            f'<div style="margin-bottom:8px"><div style="display:flex;justify-content:space-between;font-size:12.5px;margin-bottom:3px">'
            f'<span>{esc(lbl)}</span><b>{clp(val)}</b></div>'
            f'<div class="barra"><i style="width:{pct:.1f}%;background:{col}"></i></div></div>'
        )
    return out + "</div>"

# ══════════════════════════════════════════════════════════════════════
#  ETAPAS, PRESUPUESTO RECONOCIDO Y DATAFRAME DE PROYECTOS
# ══════════════════════════════════════════════════════════════════════
def mapa_etapas() -> tuple[dict[int, tuple[int, str]], dict[str, int]]:
    et_df = consulta("etapa")
    por_id: dict[int, tuple[int, str]] = {}
    por_nom: dict[str, int] = {}
    if not et_df.empty:
        for r in et_df.to_dict("records"):
            ide = entero(r.get("id_etapa"))
            nom = limpio(r.get("nombre_etapa") or r.get("nombre"))
            ordi = entero(r.get("orden")) or ide
            if ide is not None and nom:
                por_id[ide] = (ordi or ide, nom)
                por_nom[nom.lower()] = ide
    if not por_id:
        for ord_i, nom in ETAPAS_PROYECTO:
            por_id[ord_i] = (ord_i, nom)
            por_nom[nom.lower()] = ord_i
    return por_id, por_nom

def avance_por_etapa(idp: int | None, estado: str, pe: pd.DataFrame, etapas_id: dict) -> tuple[str, float, pd.DataFrame]:
    if idp is None or pe.empty:
        if estado == ESTADO_TERMINADO:
            return ETAPAS_PROYECTO[-1][1], 100.0, pd.DataFrame()
        return ETAPAS_PROYECTO[0][1], 0.0, pd.DataFrame()

    sub = pe[pe["id_proyecto"].map(entero) == idp].copy()
    if sub.empty:
        if estado == ESTADO_TERMINADO:
            return ETAPAS_PROYECTO[-1][1], 100.0, pd.DataFrame()
        return ETAPAS_PROYECTO[0][1], 0.0, pd.DataFrame()

    ordenes, nombres = [], []
    for r in sub.to_dict("records"):
        ide = entero(r.get("id_etapa"))
        ord_i, nom_e = etapas_id.get(ide, (ide or 1, f"Etapa {ide}"))
        ordenes.append(ord_i)
        nombres.append(nom_e)
    sub["orden"] = ordenes
    sub["nombre_etapa"] = nombres
    sub = sub.sort_values("orden")

    max_ord = int(sub["orden"].max())
    total_et = len(ETAPAS_PROYECTO)
    if estado == ESTADO_TERMINADO or max_ord >= total_et:
        return ETAPAS_PROYECTO[-1][1], 100.0, sub

    et_actual = dict(ETAPAS_PROYECTO).get(max_ord + 1, sub.iloc[-1]["nombre_etapa"])
    avance = (max_ord / total_et) * 100.0
    return et_actual, avance, sub

def presupuesto_reconocido_proyecto(
    pres_base: float,
    estado: str,
    pe: pd.DataFrame,
    etapas_id: dict,
    idp: int | None,
) -> tuple[float, float]:
    if pres_base <= 0:
        return 0.0, 0.0
    if estado == ESTADO_TERMINADO:
        return pres_base, 1.0
    _, av, _ = avance_por_etapa(idp, estado, pe, etapas_id)
    frac = max(0.0, min(1.0, av / 100.0))
    return pres_base * frac, frac

def sincronizar_estado_por_etapas(id_proy: int, max_orden: int):
    total_et = len(ETAPAS_PROYECTO)
    if max_orden >= total_et:
        nuevo_est = ESTADO_TERMINADO
        f_real = date.today().isoformat()
    elif max_orden >= 1:
        nuevo_est = ESTADO_EN_CURSO
        f_real = None
    else:
        nuevo_est = ESTADO_POR_INICIAR
        f_real = None

    sb().table("proyecto").update({
        "estado_proyecto": nuevo_est,
        "fecha_termino_real": f_real,
    }).eq("id_proyecto", id_proy).execute()

    if nuevo_est == ESTADO_TERMINADO:
        limpiar_sesiones_proyecto_finalizado(id_proy)

def proyectos_df() -> pd.DataFrame:
    p = consulta("proyecto")
    c = consulta("cliente")
    pe = consulta("proyecto_etapa")
    etapas_id, _ = mapa_etapas()

    if p.empty:
        return pd.DataFrame(columns=[
            "id_proyecto", "id_cliente", "id_cliente_i", "nombre_proyecto", "objetivo",
            "tipo_proyecto", "prioridad_proyecto", "estado", "fecha_inicio",
            "fecha_termino_estimada", "fecha_termino_real", "presupuesto", "presupuesto_n",
            "presupuesto_reconocido", "pct_reconocido", "cliente", "tipo_cli",
            "etapa_actual", "avance",
        ])

    cli_map: dict[int, tuple[str, str]] = {}
    if not c.empty:
        for r in c.to_dict("records"):
            idc = entero(r.get("id_cliente"))
            if idc is not None:
                emp = limpio(r.get("nombre_empresa"))
                nom = limpio(r.get("nombre_cliente"))
                cli_map[idc] = (emp or nom or f"Cliente {idc}", "Empresa" if emp else "Particular")

    filas = []
    for r in p.to_dict("records"):
        idp = entero(r.get("id_proyecto"))
        idc = entero(r.get("id_cliente"))
        est = norm_estado(r.get("estado_proyecto"))
        et_nom, av_val, hist = avance_por_etapa(idp, est, pe, etapas_id)
        max_ord = int(hist["orden"].max()) if not hist.empty else 0
        if max_ord >= len(ETAPAS_PROYECTO):
            est = ESTADO_TERMINADO
            av_val = 100.0
        elif max_ord >= 2 and est == ESTADO_POR_INICIAR:
            est = ESTADO_EN_CURSO

        pres_n = float(pd.to_numeric(r.get("presupuesto"), errors="coerce") or 0.0)
        m_rec, frac_rec = presupuesto_reconocido_proyecto(pres_n, est, pe, etapas_id, idp)
        cli_nom, cli_tipo = cli_map.get(idc, ("Proyecto personal", "Personal")) if idc is not None else ("Proyecto personal", "Personal")

        filas.append({
            **r,
            "id_proyecto": idp,
            "id_cliente_i": idc,
            "estado": est,
            "presupuesto_n": pres_n,
            "presupuesto_reconocido": m_rec,
            "pct_reconocido": frac_rec * 100.0,
            "cliente": cli_nom,
            "tipo_cli": cli_tipo,
            "etapa_actual": et_nom,
            "avance": av_val,
        })
    return pd.DataFrame(filas)

def lista_proyectos(df: pd.DataFrame):
    if df.empty:
        md('<div class="ctx" style="padding:18px 0;text-align:center">No hay proyectos para mostrar.</div>')
        return
    h = (
        '<div class="lista"><div class="fila cab cols-proy"><div>Proyecto</div><div>Cliente</div>'
        '<div>Prioridad</div><div>Estado</div><div>Presupuesto</div><div>Avance</div></div>'
    )
    for r in df.to_dict("records"):
        av = float(r.get("avance") or 0)
        h += (
            f'<div class="fila cols-proy">'
            f'<div><div class="nom">{esc(r.get("nombre_proyecto"))}</div>'
            f'<div class="sub">{esc(limpio(r.get("tipo_proyecto")))} · Etapa: {esc(r.get("etapa_actual"))}</div></div>'
            f'<div>{esc(r.get("cliente"))}<div class="sub">{esc(r.get("tipo_cli"))}</div></div>'
            f'<div>{badge_prioridad(r.get("prioridad_proyecto"))}</div>'
            f'<div>{badge_estado(r.get("estado"))}</div>'
            f'<div><b>{clp(r.get("presupuesto_n"))}</b></div>'
            f'<div><div style="font-size:12px;font-weight:600;margin-bottom:4px">{av:.0f} %</div>'
            f'<div class="barra"><i style="width:{av:.0f}%"></i></div></div>'
            f'</div>'
        )
    md(h + "</div>")

# ══════════════════════════════════════════════════════════════════════
#  GOOGLE SHEETS (SINCRONIZACIÓN SILENCIOSA EN BACKEND)
# ══════════════════════════════════════════════════════════════════════
def guardar_en_planilla_automatico(pestana: str, fila: dict) -> bool:
    webhook = str(st.secrets.get("GOOGLE_APPS_SCRIPT_WEBHOOK_URL", "")).strip()
    if not webhook:
        return False
    try:
        resp = requests.post(
            webhook,
            json={"sheet": pestana, "action": "append", "row": fila},
            timeout=10,
        )
        return resp.ok
    except Exception:
        return False

def anexar_fila_google_sheets(pestana: str, fila: dict) -> bool:
    return guardar_en_planilla_automatico(pestana, fila)

def leer_pestana_sheets(pestana: str) -> pd.DataFrame:
    webhook = str(st.secrets.get("GOOGLE_APPS_SCRIPT_WEBHOOK_URL", "")).strip()
    if webhook:
        try:
            resp = requests.get(webhook, params={"sheet": pestana}, timeout=12)
            if resp.ok:
                data = resp.json()
                if isinstance(data, list):
                    return pd.DataFrame(data)
                if isinstance(data, dict) and isinstance(data.get("rows"), list):
                    return pd.DataFrame(data["rows"])
        except Exception:
            pass

    sheet_id = str(st.secrets.get("GOOGLE_SHEETS_ID", "")).strip()
    if sheet_id:
        url_csv = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={pestana}"
        return pd.read_csv(url_csv)
    return pd.DataFrame()

# ══════════════════════════════════════════════════════════════════════
#  AGENDAMIENTO AUTOMÁTICO Y CALENDARIO
# ══════════════════════════════════════════════════════════════════════
def _parse_time_str(val) -> time | None:
    s = hora_txt(val)
    if not s:
        return None
    try:
        hh, mm = s.split(":")[:2]
        return time(int(hh), int(mm))
    except Exception:
        return None

def _mins(t: time) -> int:
    return t.hour * 60 + t.minute

def _time_from_mins(m: int) -> time:
    return time(m // 60, m % 60)

def limpiar_sesiones_proyecto_finalizado(id_proy: int):
    try:
        sb().table("sesion_trabajo").delete().eq("id_proyecto", id_proy).neq("estado", "realizada").execute()
    except Exception:
        pass

def agendar_proyectos(ids_proyectos: list[int]) -> dict:
    if not ids_proyectos:
        return {"agendadas": 0, "pendientes": 0}

    p_df = consulta("proyecto", "id_proyecto", ids_proyectos)
    ht_df = consulta("horario_trabajo")
    blq_df = consulta("bloqueo_horario")
    tut_df = consulta("tutoria")
    th_df = consulta("tutoria_horario")
    ses_df = consulta("sesion_trabajo")

    if p_df.empty or ht_df.empty:
        return {"agendadas": 0, "pendientes": 0}

    ocupado: dict[date, list[tuple[int, int]]] = {}
    if not ses_df.empty:
        for r in ses_df.to_dict("records"):
            idp_s = entero(r.get("id_proyecto"))
            if idp_s in ids_proyectos and limpio(r.get("estado")) != "realizada":
                continue
            dt = pd.to_datetime(limpio(r.get("fecha")), errors="coerce")
            t1, t2 = _parse_time_str(r.get("hora_inicio")), _parse_time_str(r.get("hora_fin"))
            if not pd.isna(dt) and t1 and t2:
                ocupado.setdefault(dt.date(), []).append((_mins(t1), _mins(t2)))

    total_agendadas, total_pendientes = 0, 0
    for pr in p_df.to_dict("records"):
        idp = entero(pr.get("id_proyecto"))
        if idp is None or norm_estado(pr.get("estado_proyecto")) == ESTADO_TERMINADO:
            continue

        try:
            sb().table("sesion_trabajo").delete().eq("id_proyecto", idp).neq("estado", "realizada").execute()
        except Exception:
            pass

        prio = limpio(pr.get("prioridad_proyecto")).lower()
        urg = entero(pr.get("urgencia")) or 3
        freq = entero(pr.get("frecuencia")) or 3
        sesiones_objetivo = max(2, min(12, (3 if prio == "alta" else (2 if prio == "media" else 1)) + (urg + freq) // 3))

        f_ini_dt = pd.to_datetime(limpio(pr.get("fecha_inicio")), errors="coerce")
        f_ini = max(hoy_agenda(), f_ini_dt.date() if not pd.isna(f_ini_dt) else hoy_agenda())
        f_fin_dt = pd.to_datetime(limpio(pr.get("fecha_termino_estimada")), errors="coerce")
        f_fin = f_fin_dt.date() if not pd.isna(f_fin_dt) and f_fin_dt.date() >= f_ini else (f_ini + timedelta(days=30))

        nuevas_sesiones = []
        dia_cur = f_ini
        while dia_cur <= f_fin and len(nuevas_sesiones) < sesiones_objetivo:
            ds_1_7 = dia_cur.weekday() + 1
            dia_bloqueado_completo = False
            rangos_blq: list[tuple[int, int]] = []
            if not blq_df.empty:
                for b in blq_df.to_dict("records"):
                    bi = pd.to_datetime(limpio(b.get("fecha_inicio")), errors="coerce")
                    bf = pd.to_datetime(limpio(b.get("fecha_fin")), errors="coerce")
                    if not pd.isna(bi) and not pd.isna(bf) and bi.date() <= dia_cur <= bf.date():
                        bt1, bt2 = _parse_time_str(b.get("hora_inicio")), _parse_time_str(b.get("hora_fin"))
                        if not bt1 or not bt2 or (_mins(bt1) == 0 and _mins(bt2) == 0):
                            dia_bloqueado_completo = True
                            break
                        rangos_blq.append((_mins(bt1), _mins(bt2)))

            if not dia_bloqueado_completo:
                rangos_tut: list[tuple[int, int]] = []
                if not tut_df.empty and not th_df.empty:
                    for t in tut_df.to_dict("records"):
                        ti = pd.to_datetime(limpio(t.get("fecha_inicio")), errors="coerce")
                        tf = pd.to_datetime(limpio(t.get("fecha_fin")), errors="coerce")
                        if not pd.isna(ti) and not pd.isna(tf) and ti.date() <= dia_cur <= tf.date():
                            idt = entero(t.get("id_tutoria"))
                            sub_th = th_df[(th_df["id_tutoria"].map(entero) == idt) & (th_df["dia_semana"].map(entero) == ds_1_7)]
                            for h in sub_th.to_dict("records"):
                                tt1, tt2 = _parse_time_str(h.get("hora_inicio")), _parse_time_str(h.get("hora_fin"))
                                if tt1 and tt2:
                                    rangos_tut.append((_mins(tt1), _mins(tt2)))

                for ht in ht_df.to_dict("records"):
                    if ht.get("activo") is False or entero(ht.get("dia_semana")) != ds_1_7:
                        continue
                    vd = pd.to_datetime(limpio(ht.get("vigente_desde")), errors="coerce")
                    vh = pd.to_datetime(limpio(ht.get("vigente_hasta")), errors="coerce")
                    if not pd.isna(vd) and dia_cur < vd.date():
                        continue
                    if not pd.isna(vh) and dia_cur > vh.date():
                        continue
                    ht1, ht2 = _parse_time_str(ht.get("hora_inicio")), _parse_time_str(ht.get("hora_fin"))
                    if not ht1 or not ht2:
                        continue

                    ini_m, fin_m = _mins(ht1), _mins(ht2)
                    bloqueos_dia = ocupado.get(dia_cur, []) + rangos_blq + rangos_tut
                    cursor = ini_m
                    encontrado = False
                    while cursor + 120 <= fin_m:
                        cand_fin = cursor + 120
                        choca = any(not (cand_fin <= o1 or cursor >= o2) for o1, o2 in bloqueos_dia)
                        if not choca:
                            nuevas_sesiones.append({
                                "id_proyecto": idp,
                                "fecha": dia_cur.isoformat(),
                                "hora_inicio": _time_from_mins(cursor).strftime("%H:%M:%S"),
                                "hora_fin": _time_from_mins(cand_fin).strftime("%H:%M:%S"),
                                "estado": "programada",
                            })
                            ocupado.setdefault(dia_cur, []).append((cursor, cand_fin))
                            encontrado = True
                            break
                        cursor += 30
                    if encontrado:
                        break
            dia_cur += timedelta(days=1)

        if nuevas_sesiones:
            try:
                sb().table("sesion_trabajo").insert(nuevas_sesiones).execute()
            except Exception:
                pass
        total_agendadas += len(nuevas_sesiones)
        total_pendientes += max(0, sesiones_objetivo - len(nuevas_sesiones))

    return {"agendadas": total_agendadas, "pendientes": total_pendientes}

def reagendar_por_bloqueo(bf_ini: date | None = None, bf_fin: date | None = None, bhi: time | None = None, bhf: time | None = None) -> str:
    ses_df = consulta("sesion_trabajo")
    blq_df = consulta("bloqueo_horario")
    if ses_df.empty or blq_df.empty:
        return "Agenda verificada sin conflictos."

    ids_afectados: set[int] = set()
    for s in ses_df.to_dict("records"):
        if limpio(s.get("estado")) == "realizada":
            continue
        dt = pd.to_datetime(limpio(s.get("fecha")), errors="coerce")
        st1, st2 = _parse_time_str(s.get("hora_inicio")), _parse_time_str(s.get("hora_fin"))
        if pd.isna(dt) or not st1 or not st2:
            continue
        d_ses = dt.date()
        sm1, sm2 = _mins(st1), _mins(st2)
        for b in blq_df.to_dict("records"):
            bi = pd.to_datetime(limpio(b.get("fecha_inicio")), errors="coerce")
            bf = pd.to_datetime(limpio(b.get("fecha_fin")), errors="coerce")
            if not pd.isna(bi) and not pd.isna(bf) and bi.date() <= d_ses <= bf.date():
                bt1, bt2 = _parse_time_str(b.get("hora_inicio")), _parse_time_str(b.get("hora_fin"))
                todo_dia = not bt1 or not bt2 or (_mins(bt1) == 0 and _mins(bt2) == 0)
                if todo_dia or not (sm2 <= _mins(bt1) or sm1 >= _mins(bt2)):
                    idp = entero(s.get("id_proyecto"))
                    if idp is not None:
                        ids_afectados.add(idp)

    if not ids_afectados:
        return "No se encontraron sesiones en conflicto con los bloqueos."

    agendar_proyectos(list(ids_afectados))
    invalidar()
    return f"Se reagendaron {len(ids_afectados)} proyecto(s) afectados por bloqueos."

def marcar_sesion_realizada(id_sesion: int, realizada: bool):
    try:
        sb().table("sesion_trabajo").update({
            "estado": "realizada" if realizada else "programada",
        }).eq("id_sesion", id_sesion).execute()
        invalidar()
    except Exception as e:
        st.error(f"No se pudo actualizar la sesión: {e}")

def eventos_calendario_df(y: int, m: int) -> pd.DataFrame:
    _, ult = calendar.monthrange(y, m)
    ini_mes, fin_mes = date(y, m, 1), date(y, m, ult)
    filas = []
    p_map = {entero(r["id_proyecto"]): limpio(r["nombre_proyecto"]) for r in consulta("proyecto").to_dict("records")}

    for r in consulta("sesion_trabajo").to_dict("records"):
        dt = pd.to_datetime(limpio(r.get("fecha")), errors="coerce")
        if not pd.isna(dt) and ini_mes <= dt.date() <= fin_mes:
            idp = entero(r.get("id_proyecto"))
            filas.append({
                "fecha": pd.Timestamp(dt.date()),
                "hora_inicio": hora_txt(r.get("hora_inicio")),
                "hora_fin": hora_txt(r.get("hora_fin")),
                "categoria": "Sesión de trabajo",
                "titulo": p_map.get(idp, f"Proyecto #{idp}"),
                "detalle": f"Estado: {limpio(r.get('estado')) or 'programada'}",
                "id_sesion": entero(r.get("id_sesion")),
                "estado_sesion": limpio(r.get("estado")) or "programada",
            })

    for r in consulta("proyecto").to_dict("records"):
        dt = pd.to_datetime(limpio(r.get("fecha_termino_estimada")), errors="coerce")
        if not pd.isna(dt) and ini_mes <= dt.date() <= fin_mes:
            filas.append({
                "fecha": pd.Timestamp(dt.date()),
                "hora_inicio": "18:00",
                "hora_fin": "18:30",
                "categoria": "Entrega",
                "titulo": f"Entrega: {limpio(r.get('nombre_proyecto'))}",
                "detalle": f"Estado: {norm_estado(r.get('estado_proyecto'))}",
                "id_sesion": None,
                "estado_sesion": None,
            })

    tut = consulta("tutoria")
    th = consulta("tutoria_horario")
    if not tut.empty and not th.empty:
        for t in tut.to_dict("records"):
            ti = pd.to_datetime(limpio(t.get("fecha_inicio")), errors="coerce")
            tf = pd.to_datetime(limpio(t.get("fecha_fin")), errors="coerce")
            if pd.isna(ti) or pd.isna(tf):
                continue
            idt = entero(t.get("id_tutoria"))
            sub_h = th[th["id_tutoria"].map(entero) == idt]
            d_cur, d_lim = max(ini_mes, ti.date()), min(fin_mes, tf.date())
            while d_cur <= d_lim:
                ds = d_cur.weekday() + 1
                for h in sub_h[sub_h["dia_semana"].map(entero) == ds].to_dict("records"):
                    filas.append({
                        "fecha": pd.Timestamp(d_cur),
                        "hora_inicio": hora_txt(h.get("hora_inicio")),
                        "hora_fin": hora_txt(h.get("hora_fin")),
                        "categoria": "Tutoría",
                        "titulo": limpio(t.get("nombre")) or "Tutoría",
                        "detalle": "Tutoría semanal",
                        "id_sesion": None,
                        "estado_sesion": None,
                    })
                d_cur += timedelta(days=1)

    for b in consulta("bloqueo_horario").to_dict("records"):
        bi = pd.to_datetime(limpio(b.get("fecha_inicio")), errors="coerce")
        bf = pd.to_datetime(limpio(b.get("fecha_fin")), errors="coerce")
        if pd.isna(bi) or pd.isna(bf):
            continue
        d_cur, d_lim = max(ini_mes, bi.date()), min(fin_mes, bf.date())
        while d_cur <= d_lim:
            filas.append({
                "fecha": pd.Timestamp(d_cur),
                "hora_inicio": hora_txt(b.get("hora_inicio")),
                "hora_fin": hora_txt(b.get("hora_fin")),
                "categoria": "Bloqueo",
                "titulo": limpio(b.get("motivo")) or limpio(b.get("tipo")).capitalize() or "Bloqueo",
                "detalle": limpio(b.get("tipo")).capitalize(),
                "id_sesion": None,
                "estado_sesion": None,
            })
            d_cur += timedelta(days=1)

    if not filas:
        return pd.DataFrame(columns=["fecha", "hora_inicio", "hora_fin", "categoria", "titulo", "detalle", "id_sesion", "estado_sesion"])
    return pd.DataFrame(filas)

# ══════════════════════════════════════════════════════════════════════
#  PANTALLA DE INICIO PÚBLICA Y LOGIN
# ══════════════════════════════════════════════════════════════════════
def pg_inicio():
    a, b, c = st.columns([5.2, 1.5, 1.7], vertical_alignment="center")
    with a:
        md(f'<div class="cli-head">{logo_html(48)}<span class="marca-t">Analitica Soluciones</span></div>')
    b.button("Portal Cliente", key="btn_ir_cli", on_click=ir, args=("login_cliente",), use_container_width=True)
    c.button("Administración", key="btn_ir_adm", type="primary", on_click=ir, args=("login_admin",), use_container_width=True)

    md(
        '<div class="hero-box">'
        '<span class="chip" style="background:rgba(255,255,255,0.14);color:#e2e8f0">Consultoría · Desarrollo · Datos</span>'
        '<h1>Soluciones tecnológicas y analíticas a la medida</h1>'
        '<p>Acompañamos a empresas y emprendedores en el diseño de aplicaciones web, automatización de procesos, '
        'integraciones y análisis de datos con seguimiento transparente por etapas.</p>'
        '</div>'
    )

    p = proyectos_df()
    c_df = consulta("cliente")
    total_p = len(p)
    en_curso = int((p["estado"] == ESTADO_EN_CURSO).sum()) if total_p else 0
    terminados = int((p["estado"] == ESTADO_TERMINADO).sum()) if total_p else 0
    pres_total = float(p["presupuesto_n"].sum()) if total_p else 0.0
    pres_rec = float(p["presupuesto_reconocido"].sum()) if total_p else 0.0

    md(
        '<div class="kpis">'
        + kpi("Proyectos gestionados", str(total_p), f"{en_curso} en curso · {terminados} entregados", True)
        + kpi("Clientes activos", str(len(c_df)), "Empresas y clientes particulares")
        + kpi("Cartera y financiamiento", clp(pres_total), f"Reconocido por avance: {clp(pres_rec)}")
        + "</div>"
    )

    col_izq, col_der = st.columns([1.15, 1])
    with col_izq:
        with st.container(key="panel_inicio_pub_proy"):
            panel_cab("Proyectos y líneas de trabajo", "Resumen de iniciativas desarrolladas y metodologías de entrega en 7 etapas.")
            if p.empty:
                md('<div class="ctx">Aún no hay proyectos públicos registrados.</div>')
            else:
                for r in p.sort_values("fecha_inicio", ascending=False, na_position="last").head(4).to_dict("records"):
                    av = float(r.get("avance") or 0)
                    md(
                        f'<div style="padding:10px 0;border-bottom:1px solid #f1f5f9">'
                        f'<div style="display:flex;justify-content:space-between;align-items:center">'
                        f'<b>{esc(r.get("nombre_proyecto"))}</b>{badge_estado(r.get("estado"))}</div>'
                        f'<div class="sub" style="margin:3px 0 6px 0">{esc(limpio(r.get("tipo_proyecto")))} · Etapa actual: {esc(r.get("etapa_actual"))}</div>'
                        f'<div class="barra"><i style="width:{av:.0f}%"></i></div></div>'
                    )

    with col_der:
        with st.container(key="panel_inicio_pub_fin"):
            panel_cab("Financiamiento y estructura de proyectos", "Distribución transparente de presupuestos por tipo de solución y modalidad.")
            md(
                '<div class="ctx" style="line-height:1.65;margin-bottom:10px">'
                'Nuestros proyectos operan con presupuestos cerrados por etapa, permitiendo reconocer avances '
                'desde la entrevista inicial hasta el despliegue final.</div>'
            )
            if total_p > 0:
                por_tipo_cli = [
                    (t, float(p.loc[p["tipo_cli"] == t, "presupuesto_n"].sum()), col)
                    for t, col in (("Empresa", C_EN_CURSO), ("Particular", C_TERMINADO), ("Personal", C_POR_INICIAR))
                ]
                md(barras("Distribución por segmento", por_tipo_cli, pres_total))
    pie_admin()

def pg_login(rol_obj: str):
    st.button("← Volver al inicio", key=f"back_{rol_obj}", on_click=ir, args=("inicio",))
    _, col_c, _ = st.columns([1.2, 1.6, 1.2])
    with col_c:
        with st.container(key=f"panel_login_{rol_obj}"):
            titulo = "Acceso Administrador" if rol_obj == "admin" else "Acceso Portal Cliente"
            sub = "Ingresa tus credenciales de administración." if rol_obj == "admin" else "Ingresa con tu correo registrado y tu RUT como contraseña."
            panel_cab(titulo, sub)

            correo_in = st.text_input("Correo electrónico", key=f"lg_mail_{rol_obj}", placeholder="correo@ejemplo.cl")
            pass_in = st.text_input(
                "Contraseña" if rol_obj == "admin" else "Contraseña (RUT)",
                type="password",
                key=f"lg_pass_{rol_obj}",
                placeholder="••••••••" if rol_obj == "admin" else "Ej: 12.345.678-9",
            )

            if st.button("Iniciar sesión", type="primary", key=f"btn_lg_{rol_obj}", use_container_width=True):
                mail_limpio = (correo_in or "").strip().lower()
                if not mail_limpio or not pass_in:
                    st.error("Completa tu correo y contraseña.")
                elif rol_obj == "admin":
                    adm_df = consulta("administrador")
                    user_ok = None
                    if not adm_df.empty:
                        for r in adm_df.to_dict("records"):
                            if limpio(r.get("correo")).lower() == mail_limpio:
                                user_ok = r
                                break
                    try:
                        sb().auth.sign_in_with_password({"email": mail_limpio, "password": pass_in})
                        ss["rol"] = "admin"
                        ss["usuario"] = user_ok or {"correo": mail_limpio, "nombre": "Administrador"}
                        ss["pantalla"] = "dashboard"
                        st.rerun()
                    except Exception:
                        pw_secret = str(st.secrets.get("ADMIN_PASSWORD", "")).strip()
                        if user_ok and pw_secret and pass_in == pw_secret:
                            ss["rol"] = "admin"
                            ss["usuario"] = user_ok
                            ss["pantalla"] = "dashboard"
                            st.rerun()
                        else:
                            st.error("Credenciales incorrectas.")
                else:
                    rut_fmt = parsear_rut_chileno(pass_in)
                    cli_df = consulta("cliente")
                    cli_match = None
                    if not cli_df.empty and rut_fmt:
                        for r in cli_df.to_dict("records"):
                            if limpio(r.get("correo_cliente")).lower() == mail_limpio and parsear_rut_chileno(r.get("rut")) == rut_fmt:
                                cli_match = r
                                break
                    if cli_match:
                        ss["rol"] = "cliente"
                        ss["usuario"] = cli_match
                        ss["pantalla"] = "cliente_inicio"
                        st.rerun()
                    else:
                        st.error("Correo o RUT no coinciden con un cliente registrado.")

# ══════════════════════════════════════════════════════════════════════
#  BARRA LATERAL Y DASHBOARD ADMINISTRACIÓN
# ══════════════════════════════════════════════════════════════════════
def sidebar_admin():
    with st.sidebar:
        md(f'<div class="cli-head">{logo_html(40)}<div><div class="marca-t" style="font-size:15px">Analitica Soluciones</div>'
           '<div class="sub">Panel de administración</div></div></div>')
        md('<div class="divisor"></div>')
        items = [
            ("dashboard", "Inicio", ":material/dashboard:"),
            ("registrar", "Registrar proyecto", ":material/add_circle:"),
            ("planillas", "Cargar planillas", ":material/table_view:"),
            ("proyectos", "Proyectos", ":material/folder_open:"),
            ("clientes", "Clientes", ":material/groups:"),
            ("tutorias", "Tutorías", ":material/school:"),
            ("personal", "Personal", ":material/badge:"),
            ("calendario", "Calendario", ":material/calendar_month:"),
            ("informes", "Informes", ":material/bar_chart:"),
        ]
        for key_p, lbl, ico in items:
            st.button(
                lbl,
                key=f"nav_{key_p}",
                icon=ico,
                type="primary" if ss["pantalla"] == key_p else "secondary",
                use_container_width=True,
                on_click=ir,
                args=(key_p,),
            )
        md('<div class="divisor"></div>')
        st.button("Cerrar sesión", key="nav_logout", icon=":material/logout:", use_container_width=True, on_click=cerrar_sesion)

def pg_dashboard():
    p = proyectos_df()
    c = consulta("cliente")
    encabezado("Panel general", "Resumen ejecutivo de proyectos, clientes y finanzas.")

    total = len(p)
    n = {e: int((p["estado"] == e).sum()) for e in ESTADOS_FORM}
    pres_total = float(p["presupuesto_n"].sum()) if total else 0.0
    pres_reconocido = float(p["presupuesto_reconocido"].sum()) if total else 0.0
    avance_prom = float(p["avance"].mean()) if total else 0.0

    md(
        '<div class="kpis">'
        + kpi("Proyectos totales", str(total), f"{n[ESTADO_EN_CURSO]} en curso · {n[ESTADO_TERMINADO]} terminados", True)
        + kpi("Por iniciar", str(n[ESTADO_POR_INICIAR]), "Pendientes de arranque")
        + kpi("Clientes", str(len(c)), "Registrados en plataforma")
        + kpi("Presupuesto acumulado", clp(pres_total), f"Reconocido: {clp(pres_reconocido)}")
        + "</div>"
    )

    with st.container(key="panel_dash_fin"):
        panel_cab("Resumen financiero y de avance", "Indicadores consolidados según el progreso por etapas.")
        md(
            '<div class="tres">'
            f'<div class="mini"><div class="l">Presupuesto base</div><div class="v">{clp(pres_total)}</div></div>'
            f'<div class="mini"><div class="l">Reconocido</div><div class="v">{clp(pres_reconocido)}</div></div>'
            f'<div class="mini"><div class="l">Avance prom.</div><div class="v">{avance_prom:.0f} %</div></div>'
            '</div>'
        )

    with st.container(key="panel_inicio_recientes"):
        panel_cab("Proyectos recientes", "Seguimiento rápido de estado, presupuesto y avance.")
        lista_proyectos(p.sort_values("fecha_inicio", ascending=False, na_position="last").head(5))
    pie_admin()

# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Registrar proyecto (sin mensajes técnicos de agenda/planilla)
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

def parsear_presupuesto(texto: str):
    t = (texto or "").strip().replace("$", "").replace(" ", "")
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
    elif orden_sel >= 2 and estado_final == ESTADO_POR_INICIAR:
        estado_final = ESTADO_EN_CURSO

    payload = {
        "id_cliente": entero(s.get("f_cliente")),
        "id_proyecto_origen": entero(s.get("f_origen")) if es_tipo(tipo, "continuidad") else None,
        "nombre_proyecto": s["f_nombre"].strip(),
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
        "fecha_termino_real": date.today().isoformat() if estado_final == ESTADO_TERMINADO else None,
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
                        "fecha_etapa": s["f_inicio"].isoformat(),
                    })
            if filas_et:
                try:
                    sb().table("proyecto_etapa").insert(filas_et).execute()
                except Exception:
                    pass
        if nuevo_id_proy is not None:
            if estado_final == ESTADO_TERMINADO:
                limpiar_sesiones_proyecto_finalizado(nuevo_id_proy)
            else:
                agendar_proyectos([nuevo_id_proy])

        fila_sheet = {**payload, "id_proyecto": nuevo_id_proy or ""}
        guardar_en_planilla_automatico("proyecto", fila_sheet)

        invalidar()
        limpiar_registro()
        s["resultado"] = ("ok", "El proyecto se registró correctamente.")
    except Exception as e:
        s["resultado"] = ("error", f"No se pudo registrar el proyecto: {e}")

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
            st.text_input("Nombre del proyecto :gray[*]", key="f_nombre", placeholder="Ingresa el nombre del proyecto")
            mensaje_error("f_nombre")

        st.text_area("Objetivo del proyecto*", key="f_objetivo", height=88,
                     placeholder="Describe el propósito del proyecto y el resultado que se espera alcanzar")
        mensaje_error("f_objetivo")

        tipo_actual = ss.get("f_tipo", "Aplicación web")
        a, b, c3 = st.columns(3)
        with a:
            st.selectbox("Tipo de proyecto :gray[*]", TIPOS_PROYECTO, key="f_tipo", index=0)
            mensaje_error("f_tipo")
        with b:
            selectbox_op("Prioridad del proyecto :gray[*]", "f_prioridad", PRIORIDADES, "Selecciona una opción")
        with c3:
            selectbox_op("Frecuencia :gray[*]", "f_frecuencia", ESCALA_1_5, "Selecciona un valor del 1 al 5")

        a, b, c3, d = st.columns([288, 248, 248, 248])
        with a:
            selectbox_op("Proyecto de origen", "f_origen", proyectos, "Selecciona un proyecto existente",
                         lambda i: proyectos.get(i, str(i)), disabled=not es_tipo(tipo_actual, "continuidad"))
            md('<div class="msg-info">Solo para proyectos de tipo Continuidad.</div>')
        with b:
            selectbox_op("Impacto (opcional)", "f_impacto", ESCALA_1_5, "Selecciona un valor del 1 al 5")
        with c3:
            selectbox_op("Urgencia :gray[*]", "f_urgencia", ESCALA_1_5, "Selecciona un valor del 1 al 5")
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
            st.selectbox("Etapa inicial", [x[1] for x in ETAPAS_PROYECTO], index=0, key="f_etapa_ini")

        md('<div class="divisor"></div>')
        md('<div><div class="sec-title">Planificación y presupuesto</div>'
           '<div class="sec-sub">Establece el período de trabajo y el importe previsto.</div></div>')
        a, b = st.columns(2)
        with a:
            st.date_input("Fecha de inicio :gray[*]", key="f_inicio", value=date.today(), format="DD/MM/YYYY")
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
            st.button("Registrar proyecto", key="btn_registrar", type="primary", icon=":material/add:",
                      use_container_width=True, on_click=registrar_proyecto)
    pie_admin()

# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Cargar planillas (sincronización y descarga general)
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
    except Exception:
        pass

def construir_dataframe_planilla_completa() -> pd.DataFrame:
    filas: list[dict] = []

    for r in consulta("cliente").to_dict("records"):
        filas.append({
            "tipo_registro": "cliente",
            "id_registro": entero(r.get("id_cliente")),
            "rut": limpio(r.get("rut")) or "",
            "nombre": limpio(r.get("nombre_cliente")) or "",
            "empresa": limpio(r.get("nombre_empresa")) or "",
            "correo": limpio(r.get("correo_cliente")) or "",
            "telefono": limpio(r.get("telefono_cliente")) or "",
            "region": limpio(r.get("region_cliente")) or "",
            "comuna": limpio(r.get("comuna_cliente")) or "",
            "objetivo": "",
            "tipo_proyecto": "",
            "prioridad": "",
            "frecuencia": "",
            "urgencia": "",
            "estado": "",
            "fecha_inicio": "",
            "fecha_fin": "",
            "hora_inicio": "",
            "hora_fin": "",
            "presupuesto": "",
        })

    for r in consulta("proyecto").to_dict("records"):
        filas.append({
            "tipo_registro": "proyecto",
            "id_registro": entero(r.get("id_proyecto")),
            "rut": "",
            "nombre": limpio(r.get("nombre_proyecto")) or "",
            "empresa": "",
            "correo": "",
            "telefono": "",
            "region": "",
            "comuna": "",
            "objetivo": limpio(r.get("objetivo")) or "",
            "tipo_proyecto": limpio(r.get("tipo_proyecto")) or "",
            "prioridad": limpio(r.get("prioridad_proyecto")) or "",
            "frecuencia": entero(r.get("frecuencia")) or "",
            "urgencia": entero(r.get("urgencia")) or "",
            "estado": norm_estado(r.get("estado_proyecto")),
            "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
            "fecha_fin": fecha_txt(r.get("fecha_termino_estimada")),
            "hora_inicio": "",
            "hora_fin": "",
            "presupuesto": limpio(r.get("presupuesto")) or "",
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
                "nombre": limpio(r.get("nombre")) or "",
                "empresa": "",
                "correo": "",
                "telefono": "",
                "region": "",
                "comuna": "",
                "objetivo": "",
                "tipo_proyecto": "",
                "prioridad": "",
                "frecuencia": "",
                "urgencia": "",
                "estado": "Activa",
                "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
                "fecha_fin": fecha_txt(r.get("fecha_fin")),
                "hora_inicio": "",
                "hora_fin": "",
                "presupuesto": "",
            })
        else:
            for h in sub_h.to_dict("records"):
                ds = entero(h.get("dia_semana"))
                dia_lbl = NUM_A_DIA.get(ds, "") if ds is not None else ""
                filas.append({
                    "tipo_registro": "tutoria",
                    "id_registro": idt,
                    "rut": "",
                    "nombre": f"{limpio(r.get('nombre')) or 'Tutoría'} ({dia_lbl})".strip(),
                    "empresa": "",
                    "correo": "",
                    "telefono": "",
                    "region": "",
                    "comuna": "",
                    "objetivo": "",
                    "tipo_proyecto": "",
                    "prioridad": "",
                    "frecuencia": "",
                    "urgencia": "",
                    "estado": "Activa",
                    "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
                    "fecha_fin": fecha_txt(r.get("fecha_fin")),
                    "hora_inicio": hora_txt(h.get("hora_inicio")),
                    "hora_fin": hora_txt(h.get("hora_fin")),
                    "presupuesto": "",
                })

    for r in consulta("bloqueo_horario").to_dict("records"):
        filas.append({
            "tipo_registro": "bloqueo_horario",
            "id_registro": entero(r.get("id_bloqueo")),
            "rut": "",
            "nombre": limpio(r.get("motivo")) or (limpio(r.get("tipo")) or "Bloqueo"),
            "empresa": "",
            "correo": "",
            "telefono": "",
            "region": "",
            "comuna": "",
            "objetivo": "",
            "tipo_proyecto": limpio(r.get("tipo")) or "",
            "prioridad": "",
            "frecuencia": "",
            "urgencia": "",
            "estado": "Bloqueado",
            "fecha_inicio": fecha_txt(r.get("fecha_inicio")),
            "fecha_fin": fecha_txt(r.get("fecha_fin")),
            "hora_inicio": hora_txt(r.get("hora_inicio")),
            "hora_fin": hora_txt(r.get("hora_fin")),
            "presupuesto": "",
        })

    if not filas:
        return pd.DataFrame(columns=["tipo_registro", "id_registro", "nombre", "estado", "fecha_inicio", "fecha_fin"])
    return pd.DataFrame(filas)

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

def sincronizar_planilla_general_sheets():
    procesados = 0
    errores: list[str] = []

    for pestana in (PLANILLA_GENERAL_SHEET, "clientes", "proyecto"):
        try:
            df = leer_pestana_sheets(pestana)
        except Exception:
            continue
        if df.empty:
            continue

        df.columns = [str(c).strip().lower() for c in df.columns]
        ids_agendar: list[int] = []

        for idx, fila in df.iterrows():
            tipo_reg = str(fila.get("tipo_registro", "")).strip().lower()
            es_cli = tipo_reg == "cliente" or (not tipo_reg and "rut" in df.columns and str(fila.get("rut", "")).strip() != "")
            es_proy = tipo_reg == "proyecto" or (not tipo_reg and "nombre_proyecto" in df.columns and str(fila.get("nombre_proyecto", "")).strip() != "")

            if es_cli:
                rut_raw = str(fila.get("rut", "")).strip()
                nombre = str(fila.get("nombre_cliente") or fila.get("nombre") or "").strip()
                correo = str(fila.get("correo_cliente") or fila.get("correo") or "").strip()
                empresa = str(fila.get("nombre_empresa") or fila.get("empresa") or "").strip() or None
                tel = str(fila.get("telefono_cliente") or fila.get("telefono") or "").strip() or None
                region = str(fila.get("region_cliente") or fila.get("region") or "").strip() or None
                comuna = str(fila.get("comuna_cliente") or fila.get("comuna") or "").strip() or None

                rut_formateado = parsear_rut_chileno(rut_raw)
                if not rut_formateado or not nombre or not valida_correo(correo):
                    errores.append(f"[{pestana}] Fila {idx + 2}: revisa RUT, nombre o correo del cliente.")
                    continue
                if tel and not valida_telefono(tel):
                    errores.append(f"[{pestana}] Fila {idx + 2}: teléfono inválido.")
                    continue
                if comuna and region and comuna not in COMUNAS_POR_REGION.get(region, []):
                    comuna = None

                sb().table("cliente").upsert({
                    "rut": rut_formateado,
                    "nombre_cliente": nombre,
                    "nombre_empresa": empresa,
                    "correo_cliente": correo,
                    "telefono_cliente": tel,
                    "region_cliente": region,
                    "comuna_cliente": comuna,
                }, on_conflict="rut").execute()
                procesados += 1

            elif es_proy:
                nom = str(fila.get("nombre_proyecto") or fila.get("nombre") or "").strip()
                obj = str(fila.get("objetivo", "")).strip()
                tipo = str(fila.get("tipo_proyecto", "")).strip() or TIPOS_PROYECTO[0]
                prio = str(fila.get("prioridad_proyecto") or fila.get("prioridad") or "Media").strip()
                freq_val = entero(fila.get("frecuencia"))
                urg_val = entero(fila.get("urgencia"))
                est = norm_estado(fila.get("estado_proyecto") or fila.get("estado") or ESTADO_POR_INICIAR)
                fini_raw = str(fila.get("fecha_inicio", "")).strip()
                fini_dt = pd.to_datetime(fini_raw, errors="coerce") if fini_raw else pd.NaT

                if not nom or not obj or pd.isna(fini_dt):
                    errores.append(f"[{pestana}] Fila {idx + 2}: revisa nombre, objetivo o fecha_inicio del proyecto.")
                    continue
                if freq_val is None or freq_val not in ESCALA_1_5 or urg_val is None or urg_val not in ESCALA_1_5:
                    errores.append(f"[{pestana}] Fila {idx + 2}: frecuencia y urgencia deben ser de 1 a 5.")
                    continue

                fterm_raw = str(fila.get("fecha_termino_estimada") or fila.get("fecha_fin") or "").strip()
                fterm_dt = pd.to_datetime(fterm_raw, errors="coerce") if fterm_raw else pd.NaT
                pres_raw = str(fila.get("presupuesto", "")).strip()
                pres_val, _ = parsear_presupuesto(pres_raw) if pres_raw else (None, None)

                payload = {
                    "id_cliente": entero(fila.get("id_cliente")),
                    "id_proyecto_origen": entero(fila.get("id_proyecto_origen")),
                    "nombre_proyecto": nom,
                    "objetivo": obj,
                    "tipo_proyecto": tipo,
                    "prioridad_proyecto": prio,
                    "frecuencia": freq_val,
                    "impacto": entero(fila.get("impacto")),
                    "urgencia": urg_val,
                    "factibilidad": entero(fila.get("factibilidad")),
                    "estado_proyecto": est,
                    "fecha_inicio": fini_dt.date().isoformat(),
                    "fecha_termino_estimada": fterm_dt.date().isoformat() if not pd.isna(fterm_dt) else None,
                    "presupuesto": pres_val,
                }
                idp_sheet = entero(fila.get("id_proyecto"))
                if idp_sheet is not None:
                    res_up = sb().table("proyecto").upsert({**payload, "id_proyecto": idp_sheet}, on_conflict="id_proyecto").execute()
                else:
                    res_up = sb().table("proyecto").insert(payload).execute()
                idp_saved = entero(((res_up.data or [{}])[0]).get("id_proyecto")) or idp_sheet
                if idp_saved is not None:
                    ids_agendar.append(idp_saved)
                procesados += 1

        if ids_agendar:
            agendar_proyectos(ids_agendar)

    registrar_carga_log(
        nombre_archivo="sincronizacion_google_sheets",
        tipo_plantilla="General",
        estado_carga="completada" if procesados > 0 and not errores else ("parcial" if procesados > 0 else "error"),
        filas_total=procesados + len(errores),
        errores=errores,
    )

    if procesados > 0:
        invalidar()
        st.success(f"Sincronización completada: {procesados} registro(s) actualizados desde Google Sheets.")
    elif not errores:
        st.warning("No se encontraron registros nuevos para sincronizar en Google Sheets.")
    if errores:
        st.warning("Observaciones en la sincronización:\n- " + "\n- ".join(errores))

def pg_planillas():
    encabezado("Cargar planillas", "Sincroniza desde Google Sheets y descarga la planilla consolidada con todo lo registrado.")
    with st.container(key="panel_planillas"):
        panel_cab("Sincronización con Google Sheets", "Todo lo registrado en la app se guarda automáticamente en la planilla.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Sincronizar desde Google Sheets", type="primary", icon=":material/sync:", key="btn_sync_sheets_general", use_container_width=True):
                sincronizar_planilla_general_sheets()
        with c2:
            st.download_button(
                "Descargar planilla",
                planilla_completa_excel(),
                file_name=f"planilla_general_{hoy_agenda():%Y%m%d}.xlsx",
                icon=":material/download:",
                key="btn_descargar_planilla_general",
                use_container_width=True,
            )

        df_preview = construir_dataframe_planilla_completa()
        st.caption(f"{len(df_preview)} registro(s) disponibles en la planilla.")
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
    _, por_nom = mapa_etapas()
    try:
        if ya_completada:
            ids_a_borrar = [
                por_nom.get(nom_et.lower()) or ord_i
                for ord_i, nom_et in ETAPAS_PROYECTO
                if ord_i >= orden_etapa
            ]
            if ids_a_borrar:
                sb().table("proyecto_etapa").delete().eq("id_proyecto", id_proy).in_("id_etapa", ids_a_borrar).execute()
            nuevo_max = orden_etapa - 1
        else:
            existentes_df = sb().table("proyecto_etapa").select("id_etapa").eq("id_proyecto", id_proy).execute().data or []
            existentes_ids = {entero(x.get("id_etapa")) for x in existentes_df}
            nuevas = []
            for ord_i, nom_et in ETAPAS_PROYECTO:
                if ord_i <= orden_etapa:
                    ide = por_nom.get(nom_et.lower()) or ord_i
                    if ide not in existentes_ids:
                        nuevas.append({
                            "id_proyecto": id_proy,
                            "id_etapa": ide,
                            "fecha_etapa": date.today().isoformat(),
                        })
            if nuevas:
                sb().table("proyecto_etapa").insert(nuevas).execute()
            nuevo_max = orden_etapa

        sincronizar_estado_por_etapas(id_proy, nuevo_max)
        invalidar()
    except Exception as e:
        st.error(f"No se pudo actualizar la etapa: {e}")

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
    prio_txt = f"Prioridad {str(limpio(r.get('prioridad_proyecto')) or 'media').lower()}"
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

    cod = f"PRJ-{idp:03d}" if idp is not None else "PRJ"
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
            f'<div class="barra"><i style="width:{av_calc:.0f}%"></i></div></div></div>'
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
                sub_txt = fechas_por_orden.get(ord_i, "Completada") if done else ("En curso" if is_curr else "Pendiente")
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

    opciones_tab = ["Todos", ESTADO_EN_CURSO, ESTADO_TERMINADO, ESTADO_POR_INICIAR]
    etiquetas_tab = {"Todos": f"Todos ({len(p)})"} | {e: f"{ETIQUETA_ESTADO[e]} ({n[e]})" for e in ESTADOS_FORM}
    sel_estado_tab = tabs("proy_estado_tab", opciones_tab, etiquetas_tab)

    with st.container(key="panel_filtros_proy"):
        a, b, c = st.columns([2.6, 1.2, 1.2])
        q = a.text_input("Buscar", key="fp_q", placeholder="Buscar por proyecto o cliente")
        tip = b.selectbox("Tipo de proyecto", sorted(p["tipo_proyecto"].dropna().unique()) or TIPOS_PROYECTO,
                          key="fp_tipo", index=None, placeholder="Todos")
        pri = c.selectbox("Prioridad", PRIORIDADES, key="fp_prioridad", index=None, placeholder="Todas")
        st.button("Limpiar filtros", key="fp_limpiar", on_click=limpiar_filtros, args=("fp_",))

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
    if s.get("nc_tel") and not valida_telefono(s["nc_tel"]):
        err["nc_tel"] = "Ingresa un teléfono válido."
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
        "telefono_cliente": (s.get("nc_tel") or "").strip() or None,
        "region_cliente": s.get("nc_region"),
        "comuna_cliente": s.get("nc_comuna"),
    }
    try:
        res_ins = sb().table("cliente").insert(payload).execute()
        idc_nuevo = entero(((res_ins.data or [{}])[0]).get("id_cliente"))
        fila_sheet = {**payload, "tipo_registro": "cliente", "id_cliente": idc_nuevo or ""}
        guardar_en_planilla_automatico("planilla", fila_sheet)
        anexar_fila_google_sheets("clientes", fila_sheet)

        invalidar()
        for k in ("nc_nombre", "nc_rut", "nc_correo", "nc_tel", "nc_empresa"):
            s[k] = ""
        s["nc_region"] = None
        s["nc_comuna"] = None
        s["resultado_cli"] = ("ok", "Registro exitoso")
    except Exception as e:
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
        banner("Registro de cliente", r[1], "ok" if r[0] == "ok" else "error")

    with st.expander("Registrar cliente", expanded=bool(ss.get("errores"))):
        err = ss.get("errores", {})
        st.markdown(css_errores(err), unsafe_allow_html=True)
        a, b = st.columns([2, 1.4])
        with a:
            st.text_input("Nombre del cliente *", key="nc_nombre", placeholder="Nombre y apellido")
            mensaje_error("nc_nombre")
        with b:
            st.text_input("RUT *", key="nc_rut", max_chars=12, placeholder="Ej: 12.345.678-9")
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
#  ADMINISTRACIÓN · Tutorías (días válidos estrictos según rango de fechas)
# ══════════════════════════════════════════════════════════════════════
def pg_tutorias():
    hoy = date.today()
    encabezado("Tutorías", "Registro y gestión de tutorías académicas y sus horarios semanales.")

    if ss.pop("_limpiar_tut_nom", False):
        ss["tut_nom"] = ""

    if ss.get("tut_msg"):
        tipo_m, txt_m = ss.pop("tut_msg")
        banner("Tutorías", txt_m, tipo_m)

    with st.container(key="panel_reg_tutoria"):
        panel_cab("Registrar nueva tutoría", "Define el nombre de la tutoría, el período de vigencia y los días que caen en ese rango.")
        tnom = st.text_input("Nombre de la tutoría *", key="tut_nom", placeholder="Tutoría de Matemáticas")
        ta, tb = st.columns(2)
        tf_ini = ta.date_input("Fecha de inicio *", value=hoy, format="DD/MM/YYYY", key="tut_fini")
        tf_fin = tb.date_input("Fecha de término *", value=hoy, format="DD/MM/YYYY", key="tut_ffin")

        rango_valido = tf_fin >= tf_ini
        dias_validos = dias_presentes_en_rango(tf_ini, tf_fin) if rango_valido else []

        if not rango_valido:
            st.error("La fecha de término debe ser igual o posterior a la fecha de inicio.")
        elif len(dias_validos) < 7:
            st.caption(f"Días existentes entre {tf_ini:%d/%m/%Y} y {tf_fin:%d/%m/%Y}: {', '.join(dias_validos)}")

        todos_tut = st.checkbox(
            "Seleccionar todos los días disponibles en el rango",
            key="tut_todos_dias",
            disabled=not rango_valido or len(dias_validos) == 0,
        )

        # Mantener selección previa solo si pertenece a dias_validos
        prev_dias = [d for d in (ss.get("tut_dias") or []) if d in dias_validos]
        if todos_tut:
            dias_sugeridos = dias_validos
        elif prev_dias:
            dias_sugeridos = prev_dias
        elif dias_validos:
            dias_sugeridos = [dias_validos[0]]
        else:
            dias_sugeridos = []

        # Sincronizar clave del multiselect para evitar días fuera del rango
        rango_firma = f"{tf_ini.isoformat()}_{tf_fin.isoformat()}_{todos_tut}"
        if ss.get("_tut_rango_firma") != rango_firma:
            ss["_tut_rango_firma"] = rango_firma
            ss["tut_dias"] = dias_sugeridos

        dias_tut_sel = st.multiselect(
            "Días de la semana *",
            options=dias_validos,
            key="tut_dias",
            disabled=not rango_valido or len(dias_validos) == 0,
            placeholder="Selecciona uno o más días del rango",
        )

        th1, th2 = st.columns(2)
        thi = th1.time_input("Hora inicio *", value=time(10, 0), key="tut_hi")
        thf = th2.time_input("Hora fin *", value=time(12, 0), key="tut_hf")

        if st.button("Registrar tutoría", type="primary", icon=":material/add:", key="btn_reg_tut"):
            dias_fuera = [d for d in dias_tut_sel if d not in dias_validos]
            if not (tnom or "").strip():
                st.error("Ingresa el nombre de la tutoría.")
            elif not rango_valido:
                st.error("La fecha de término debe ser igual o posterior a la fecha de inicio.")
            elif not dias_tut_sel:
                st.error("Selecciona al menos un día de la semana.")
            elif dias_fuera:
                st.error(
                    f"Los días {', '.join(dias_fuera)} no ocurren entre {tf_ini:%d/%m/%Y} y {tf_fin:%d/%m/%Y}. "
                    f"Días disponibles en ese rango: {', '.join(dias_validos)}."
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
                            "id_tutoria": idt or "",
                            "nombre": tnom.strip(),
                            "dia": d,
                            "fecha_inicio": tf_ini.isoformat(),
                            "fecha_fin": tf_fin.isoformat(),
                            "hora_inicio": thi.strftime("%H:%M"),
                            "hora_fin": thf.strftime("%H:%M"),
                        })

                    ss["_limpiar_tut_nom"] = True
                    ss.pop("_tut_rango_firma", None)
                    invalidar()
                    ss["tut_msg"] = ("ok", f"Tutoría registrada correctamente para {', '.join(dias_tut_sel)}.")
                    st.rerun()
                except Exception as e:
                    st.error(f"No se pudo registrar la tutoría: {e}")

    tut = consulta("tutoria")
    th = consulta("tutoria_horario")
    with st.container(key="panel_lista_tutorias"):
        panel_cab("Tutorías registradas", f"{len(tut)} tutorías en el sistema")
        if tut.empty:
            md('<div class="ctx" style="padding:12px 0">Aún no hay tutorías registradas.</div>')
        else:
            filas = []
            for r in tut.to_dict("records"):
                idt = entero(r.get("id_tutoria"))
                sub_h = th[th["id_tutoria"].map(entero) == idt] if not th.empty else pd.DataFrame()
                if sub_h.empty:
                    filas.append({
                        "ID": idt,
                        "Tutoría": limpio(r.get("nombre")) or "—",
                        "Inicio": fecha_txt(r.get("fecha_inicio")),
                        "Término": fecha_txt(r.get("fecha_fin")),
                        "Día": "—",
                        "Horario": "Sin horario",
                    })
                else:
                    for h in sub_h.to_dict("records"):
                        ds = entero(h.get("dia_semana"))
                        dia_lbl = NUM_A_DIA.get(ds, DIAS_SEMANA[ds % 7]) if ds is not None else "—"
                        filas.append({
                            "ID": idt,
                            "Tutoría": limpio(r.get("nombre")) or "—",
                            "Inicio": fecha_txt(r.get("fecha_inicio")),
                            "Término": fecha_txt(r.get("fecha_fin")),
                            "Día": dia_lbl,
                            "Horario": formato_rango_horario(hora_txt(h.get("hora_inicio")), hora_txt(h.get("hora_fin"))),
                        })
            st.dataframe(pd.DataFrame(filas), use_container_width=True, hide_index=True)
    pie_admin()

# ══════════════════════════════════════════════════════════════════════
#  ADMINISTRACIÓN · Personal
# ══════════════════════════════════════════════════════════════════════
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
                    except Exception as e:
                        st.error(f"Error al guardar horario: {e}")

    with c2:
        with st.container(key="panel_pers_bloqueo"):
            panel_cab("Bloquear horario", "Registra bloqueos (00:00 a 00:00 = todo el día) y reagenda sesiones afectadas.")
            btipo = st.selectbox("Tipo de bloqueo", TIPOS_BLOQUEO, key="blq_tipo")
            bmot = st.text_input("Motivo", key="blq_mot", placeholder="Ej: Vacaciones, trámite médico o reunión")
            ba, bb = st.columns(2)
            bf_ini = ba.date_input("Desde", value=hoy, format="DD/MM/YYYY", key="blq_fini")
            bf_fin = bb.date_input("Hasta", value=hoy, format="DD/MM/YYYY", key="blq_ffin")
            bh1, bh2 = st.columns(2)
            bhi = bh1.time_input("Hora inicio", value=time(0, 0), key="blq_hi")
            bhf = bh2.time_input("Hora fin", value=time(0, 0), key="blq_hf")
            if st.button("Registrar bloqueo", type="primary", icon=":material/block:", key="btn_reg_blq", use_container_width=True):
                if bf_fin >= bf_ini:
                    try:
                        payload_blq = {
                            "tipo": btipo.strip().lower(),
                            "motivo": (bmot or "").strip() or None,
                            "fecha_inicio": bf_ini.isoformat(),
                            "fecha_fin": bf_fin.isoformat(),
                            "hora_inicio": bhi.strftime("%H:%M:%S") if bhi else None,
                            "hora_fin": bhf.strftime("%H:%M:%S") if bhf else None,
                        }
                        res_blq = sb().table("bloqueo_horario").insert(payload_blq).execute()
                        id_blq = entero(((res_blq.data or [{}])[0]).get("id_bloqueo"))
                        guardar_en_planilla_automatico("planilla", {
                            **payload_blq,
                            "tipo_registro": "bloqueo_horario",
                            "id_bloqueo": id_blq or "",
                        })
                        msg_reag = reagendar_por_bloqueo(bf_ini, bf_fin, bhi, bhf)
                        ss["_limpiar_blq_mot"] = True
                        invalidar()
                        ss["pers_msg"] = ("ok", f"Bloqueo registrado. {msg_reag}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al registrar bloqueo: {e}")
                else:
                    st.error("La fecha final debe ser igual o posterior a la inicial.")

            if st.button("Limpiar sesiones en bloqueos existentes", icon=":material/autorenew:", key="btn_reag_blq_pers", use_container_width=True):
                msg_reag = reagendar_por_bloqueo()
                ss["pers_msg"] = ("ok", msg_reag)
                st.rerun()

    with st.container(key="panel_pers_cuenta"):
        panel_cab("Datos de contacto y contraseña", "Actualiza tu correo electrónico, teléfono o contraseña de acceso.")
        ca, cb = st.columns(2)
        adm_correo_new = ca.text_input("Correo electrónico *", value=u_adm.get("correo", ""), key="adm_pf_correo")
        adm_tel_new = cb.text_input("Teléfono", value=u_adm.get("telefono", ""), key="adm_pf_tel", placeholder="+56 9 1234 5678")
        if st.button("Actualizar datos de contacto", type="primary", icon=":material/save:", key="btn_adm_datos"):
            if not valida_correo(adm_correo_new):
                st.error("Ingresa un correo electrónico válido.")
            elif adm_tel_new and not valida_telefono(adm_tel_new):
                st.error("Ingresa un teléfono válido.")
            else:
                try:
                    id_adm = entero(u_adm.get("id_admin"))
                    cambios_adm = {
                        "correo": adm_correo_new.strip(),
                        "telefono": (adm_tel_new or "").strip() or None,
                    }
                    if id_adm is not None:
                        sb().table("administrador").update(cambios_adm).eq("id_admin", id_adm).execute()
                    if adm_correo_new.strip().lower() != (u_adm.get("correo") or "").strip().lower():
                        try:
                            sb().auth.update_user({"email": adm_correo_new.strip()})
                        except Exception:
                            pass
                    ss["usuario"] = {**u_adm, **cambios_adm}
                    invalidar()
                    ss["pers_msg"] = ("ok", "Datos de contacto del administrador actualizados correctamente.")
                    st.rerun()
                except Exception as e:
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
                except Exception as e:
                    st.error(f"No se pudo cambiar la contraseña: {e}")

    ht_df = consulta("horario_trabajo")
    blq_df = consulta("bloqueo_horario")
    with st.container(key="panel_pers_disp"):
        panel_cab("Disponibilidad y resumen personal", "Consulta tus jornadas configuradas y bloqueos activos.")
        d_a, d_b = st.columns(2)
        with d_a:
            md('<div class="sec-title" style="margin-bottom:8px">Jornadas laborales registradas</div>')
            if ht_df.empty:
                md('<div class="ctx">No hay jornadas configuradas aún.</div>')
            else:
                v_ht = ht_df.copy()
                v_ht["Día"] = v_ht["dia_semana"].map(lambda x: NUM_A_DIA.get(entero(x), "—"))
                v_ht["Horario"] = v_ht.apply(
                    lambda r: formato_rango_horario(hora_txt(r["hora_inicio"]), hora_txt(r["hora_fin"])),
                    axis=1,
                )
                v_ht["Vigente desde"] = v_ht["vigente_desde"].map(fecha_txt)
                v_ht["Vigente hasta"] = v_ht["vigente_hasta"].map(fecha_txt)
                st.dataframe(
                    v_ht[["Día", "Horario", "Vigente desde", "Vigente hasta", "activo"]].rename(columns={"activo": "Activo"}),
                    use_container_width=True, hide_index=True,
                )
        with d_b:
            md('<div class="sec-title" style="margin-bottom:8px">Bloqueos de horario registrados</div>')
            if blq_df.empty:
                md('<div class="ctx">No hay bloqueos de horario registrados.</div>')
            else:
                v_blq = blq_df.copy()
                v_blq["Tipo"] = v_blq["tipo"].map(lambda x: str(x).capitalize() if limpio(x) else "—")
                v_blq["Desde"] = v_blq["fecha_inicio"].map(fecha_txt)
                v_blq["Hasta"] = v_blq["fecha_fin"].map(fecha_txt)
                v_blq["Horario"] = v_blq.apply(
                    lambda r: formato_rango_bloqueo(hora_txt(r["hora_inicio"]), hora_txt(r["hora_fin"])),
                    axis=1,
                )
                st.dataframe(
                    v_blq[["Tipo", "motivo", "Desde", "Hasta", "Horario"]].rename(columns={"motivo": "Motivo"}),
                    use_container_width=True, hide_index=True,
                )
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
                            f'<div>{badge_estado(ESTADO_TERMINADO if esta_hecha else ESTADO_EN_CURSO)}</div></div>'
                        )
                else:
                    badge_cls = "b-term" if cat == "Tutoría" else ("b-alta" if cat == "Bloqueo" else "b-media")
                    md(
                        f'<div class="bloque-dia-card">'
                        f'<div><b>{esc(rango_h or "—")}</b> · {esc(r["titulo"])} <span class="ctx">({esc(r["detalle"])})</span></div>'
                        f'<div><span class="badge {badge_cls}">{esc(cat)}</span></div></div>'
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
#  ADMINISTRACIÓN · Informes (incluye Looker / Data Studio)
# ══════════════════════════════════════════════════════════════════════
def excel_informe() -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nombre, hoja in (("proyecto", "Proyectos"), ("cliente", "Clientes"),
                             ("proyecto_etapa", "Etapas"), ("tutoria", "Tutorías")):
            consulta(nombre).to_excel(w, sheet_name=hoja, index=False)
    return buf.getvalue()

def pg_informes():
    p = proyectos_df()
    c = consulta("cliente")
    ahora = datetime.now()
    n = {e: int((p["estado"] == e).sum()) for e in ESTADOS_FORM}
    total = len(p)

    a, b = st.columns([6, 1.5], vertical_alignment="center")
    with a:
        encabezado("Informes", "Vista rápida de proyectos, clientes y finanzas para una toma de decisiones clara.")
    with b:
        st.download_button("Exportar informe", excel_informe(), icon=":material/download:", key="dl_informe",
                           file_name=f"informe_{ahora:%Y%m%d}.xlsx", use_container_width=True)

    with st.container(key="panel_looker"):
        panel_cab(
            "Panel Ejecutivo · Looker Studio",
            "Datos sincronizados en tiempo real con la base de datos de Analítica Soluciones.",
        )
        looker_url = str(st.secrets.get("LOOKER_DASHBOARD_URL", "")).strip()
        if looker_url:
            components.iframe(src=looker_url, height=750, scrolling=False)
        else:
            st.warning("Falta configurar LOOKER_DASHBOARD_URL en .streamlit/secrets.toml")

    md(
        f'<div style="display:flex;justify-content:space-between;align-items:center">'
        f'<div style="display:flex;gap:12px"><span class="chip">{MESES[ahora.month - 1].capitalize()} {ahora.year}</span>'
        f'<span class="chip">{total} proyectos</span></div>'
        f'<span class="ctx" style="font-size:12px">Estado al {ahora:%d/%m/%Y %H:%M} · {total} proyectos · {len(c)} clientes</span></div>'
    )

    avance_prom = float(p["avance"].mean()) if total else 0.0
    n_emp = int(c["nombre_empresa"].map(lambda x: bool(limpio(x))).sum()) if not c.empty else 0
    n_part = len(c) - n_emp
    pres_total = float(p["presupuesto_n"].sum())
    por_tipo = {t: float(p.loc[p["tipo_cli"] == t, "presupuesto_n"].sum()) for t in ("Empresa", "Particular", "Personal")}
    md(
        '<div class="kpis">'
        + kpi("Proyectos", str(total), f"{n[ESTADO_EN_CURSO]} en curso · {n[ESTADO_TERMINADO]} terminados · {n[ESTADO_POR_INICIAR]} por iniciar", True)
        + kpi("Avance promedio", f"{avance_prom:.0f} %".replace(".", ","), f"Promedio de los {total} proyectos")
        + kpi("Clientes únicos", str(len(c)), f"{n_emp} empresas · {n_part} particulares")
        + kpi("Presupuesto total", clp(pres_total),
              f"Empresa {clp(por_tipo['Empresa'])} · Particular {clp(por_tipo['Particular'])} · Personal {clp(por_tipo['Personal'])}")
        + "</div>"
    )
    md(f'<div class="aviso">{svg("info", 18)}Los indicadores muestran el resumen acumulado de proyectos, clientes y finanzas. '
       'Los importes corresponden al presupuesto registrado en cada proyecto.</div>')

    md(f'<div style="display:flex;justify-content:space-between;align-items:center"><span class="sec-t">Proyectos</span>'
       f'<span class="ctx">{total} proyectos · {n[ESTADO_EN_CURSO]} en curso · {n[ESTADO_TERMINADO]} terminados · {n[ESTADO_POR_INICIAR]} por iniciar</span></div>')
    with st.container(key="panel_inf_proy"):
        panel_cab("Estado y avance", "Vista general de la cartera de proyectos y su avance acumulado.")
        donut([("En curso", n[ESTADO_EN_CURSO], C_EN_CURSO), ("Terminado", n[ESTADO_TERMINADO], C_TERMINADO),
               ("Por iniciar", n[ESTADO_POR_INICIAR], C_POR_INICIAR)], str(total), "proyectos")
        md(f'<div class="nota-pie">{n[ESTADO_EN_CURSO]} proyectos están en curso, {n[ESTADO_TERMINADO]} ya fueron entregados '
           f'y {n[ESTADO_POR_INICIAR]} esperan iniciar.</div>')

    con_cli = int(p["id_cliente_i"].notna().sum())
    md(f'<div style="display:flex;justify-content:space-between;align-items:center"><span class="sec-t">Clientes</span>'
       f'<span class="ctx">{len(c)} clientes · {n_emp} empresas · {n_part} particulares</span></div>')
    with st.container(key="panel_inf_cli"):
        panel_cab("Distribución de clientes", "Vista general de la composición de clientes asociados a proyectos.")
        donut([("Empresas", n_emp, C_EN_CURSO), ("Particulares", n_part, C_TERMINADO)], str(len(c)), "clientes")
        md(f'<div class="nota-pie">{n_emp} clientes son empresas y {n_part} son clientes particulares. {con_cli} proyectos están asociados '
           f'a clientes y {total - con_cli} proyectos son personales.</div>')

    md('<div style="display:flex;justify-content:space-between;align-items:center"><span class="sec-t">Finanzas</span>'
       '<span class="ctx">Presupuestos registrados · Sin cobros ni gastos registrados</span></div>')
    with st.container(key="panel_inf_fin"):
        panel_cab("Distribución del presupuesto", f"{clp(pres_total)} en {total} proyectos · Escala común de $0 a {clp(pres_total)}")
        por_estado = [(ETIQUETA_ESTADO[e], float(p.loc[p["estado"] == e, "presupuesto_n"].sum()), COLOR_ESTADO[e])
                      for e in (ESTADO_EN_CURSO, ESTADO_TERMINADO, ESTADO_POR_INICIAR)]
        md(barras("Por estado de proyecto", por_estado, pres_total)
           + barras("Por tipo de cliente", [("Empresa", por_tipo["Empresa"], C_EN_CURSO),
                                            ("Particular", por_tipo["Particular"], C_TERMINADO),
                                            ("Personal", por_tipo["Personal"], C_POR_INICIAR)], pres_total))
        md('<div class="nota-pie">El presupuesto no equivale a ingresos. Cobros y gastos no registrados: '
           'no se calculan ganancia ni saldo por cobrar.</div>')
    pie_admin()

# ══════════════════════════════════════════════════════════════════════
#  ENVÍO DE CORREO DESDE CLIENTE AL ADMINISTRADOR (SMTP Gmail con contraseña de app)
# ══════════════════════════════════════════════════════════════════════
def obtener_correo_admin_destino() -> str:
    mail_secret = str(st.secrets.get("ADMIN_EMAIL", "")).strip()
    if mail_secret and "@" in mail_secret:
        return mail_secret
    adm = consulta("administrador")
    if not adm.empty:
        for r in adm.to_dict("records"):
            mail = limpio(r.get("correo"))
            if mail and "@" in str(mail):
                return str(mail).strip()
    return "analiticasoluciones26@gmail.com"

def enviar_correo_cliente_a_admin(
    cliente_info: dict,
    asunto: str,
    cuerpo: str,
    proyecto_nom: str | None,
) -> dict:
    smtp_host = str(st.secrets.get("SMTP_HOST", "smtp.gmail.com")).strip()
    smtp_port = int(st.secrets.get("SMTP_PORT", 587))
    smtp_user = str(st.secrets.get("SMTP_USER", "")).strip()
    smtp_pass = str(st.secrets.get("SMTP_PASS", "")).strip().replace(" ", "")
    destinatario = str(st.secrets.get("ADMIN_EMAIL") or smtp_user or obtener_correo_admin_destino()).strip()

    correo_cli = (limpio(cliente_info.get("correo_cliente")) or "").strip()
    nombre_cli = (limpio(cliente_info.get("nombre_cliente")) or "Cliente").strip()
    rut_cli = (limpio(cliente_info.get("rut")) or "").strip()

    if not smtp_user or not smtp_pass:
        return {
            "enviado": False,
            "mensaje": "No fue posible enviar el correo en este momento. Intenta nuevamente más tarde.",
        }

    msg = EmailMessage()
    msg["Subject"] = f"Contacto de {nombre_cli}: {asunto.strip()}" + (f" ({proyecto_nom})" if proyecto_nom else "")
    msg["From"] = smtp_user
    msg["To"] = destinatario
    if correo_cli and valida_correo(correo_cli):
        msg["Reply-To"] = correo_cli
    msg.set_content(
        f"De: {nombre_cli} (RUT: {rut_cli}) <{correo_cli}>\n"
        f"Proyecto: {proyecto_nom or 'General'}\n\n"
        f"{cuerpo.strip()}"
    )

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return {"enviado": True, "mensaje": "Mensaje enviado."}
    except Exception as e:
        return {"enviado": False, "mensaje": f"Error: {e}"}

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

    estados_norm, etapas_act, avances, pres_reconocidos, pct_reconocidos = [], [], [], [], []
    for r in p.to_dict("records"):
        idp = entero(r["id_proyecto"])
        est = norm_estado(r["estado_proyecto"])
        et_nom, av_et, hist = avance_por_etapa(idp, est, pe, etapas_id)
        max_ord = int(hist["orden"].max()) if not hist.empty else 0
        if max_ord >= len(ETAPAS_PROYECTO):
            est = ESTADO_TERMINADO
            av_et = 100.0
        elif max_ord >= 2 and est == ESTADO_POR_INICIAR:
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

def pg_cliente_inicio():
    u = cabecera_cliente()
    p, pe, etapas_id = datos_cliente()
    nombre = (limpio(u.get("nombre_cliente")) or "").split(" ")[0]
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
        panel_cab("Contactar al administrador", "Envía un mensaje directo al administrador sobre tu cuenta o proyecto.")
        opts_proy = {entero(r["id_proyecto"]): limpio(r["nombre_proyecto"]) for r in p.to_dict("records") if entero(r["id_proyecto"]) is not None}
        sel_p = st.selectbox("Proyecto relacionado (opcional)", options=[None] + list(opts_proy.keys()),
                             format_func=lambda x: "General" if x is None else opts_proy.get(x, str(x)),
                             key="msg_proy")
        asunto_m = st.text_input("Asunto *", key="msg_asunto", placeholder="Ej: Consulta sobre avance o reunión")
        cuerpo_m = st.text_area("Mensaje *", key="msg_cuerpo", height=84, placeholder="Escribe tu mensaje para el administrador")

        if st.button("Enviar correo al administrador", type="primary", icon=":material/send:", key="btn_enviar_msg"):
            if not (asunto_m or "").strip() or not (cuerpo_m or "").strip():
                ss["resultado_msg"] = ("error", "Completa el asunto y el mensaje antes de enviar.")
            else:
                proy_nom = opts_proy.get(entero(sel_p)) if sel_p is not None else None
                res_mail = enviar_correo_cliente_a_admin(u, asunto_m, cuerpo_m, proy_nom)
                estado_db = "Enviado" if res_mail["enviado"] else "Error"
                try:
                    sb().table("mensaje_contacto").insert({
                        "id_cliente": entero(u.get("id_cliente")),
                        "id_proyecto": entero(sel_p),
                        "asunto": asunto_m.strip(),
                        "mensaje": cuerpo_m.strip(),
                        "estado_envio": estado_db,
                    }).execute()
                    invalidar()
                except Exception:
                    pass

                if res_mail["enviado"]:
                    for k in ("msg_asunto", "msg_cuerpo"):
                        ss.pop(k, None)
                    ss["resultado_msg"] = ("ok", res_mail["mensaje"])
                else:
                    ss["resultado_msg"] = ("error", res_mail["mensaje"])
            st.rerun()

        rm = ss.get("resultado_msg")
        if rm:
            banner("Contacto", rm[1], "ok" if rm[0] == "ok" else "error")
    pie_admin()

def guardar_perfil():
    s = ss
    u = s["usuario"]
    err: dict[str, str] = {}
    if not (s.get("pf_nombre") or "").strip():
        err["pf_nombre"] = "Ingresa tu nombre."
    if not valida_correo(s.get("pf_correo", "")):
        err["pf_correo"] = "Ingresa un correo electrónico válido."
    if s.get("pf_tel") and not valida_telefono(s["pf_tel"]):
        err["pf_tel"] = "Ingresa un teléfono válido."
    s["errores"] = err
    if err:
        s["resultado_pf"] = None
        return
    cambios = {
        "nombre_cliente": s["pf_nombre"].strip(),
        "correo_cliente": s["pf_correo"].strip(),
        "telefono_cliente": (s.get("pf_tel") or "").strip() or None,
        "nombre_empresa": (s.get("pf_empresa") or "").strip() or None,
        "region_cliente": s.get("pf_region"),
        "comuna_cliente": s.get("pf_comuna"),
    }
    try:
        sb().table("cliente").update(cambios).eq("id_cliente", entero(u["id_cliente"])).execute()
        s["usuario"] = {**u, **cambios}
        s["resultado_pf"] = ("ok", "Tus datos se guardaron correctamente.")
    except Exception as e:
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

        md('<div class="divisor"></div>')
        h, b1 = st.columns([8, 2], vertical_alignment="center")
        with h:
            md('<div class="form-hint">Revisa la información antes de guardar los cambios.</div>')
        with b1:
            st.button("Guardar cambios", type="primary", icon=":material/check:", key="btn_guardar_pf",
                      use_container_width=True, on_click=guardar_perfil)
    pie_admin()

# ══════════════════════════════════════════════════════════════════════
#  EJECUCIÓN
# ══════════════════════════════════════════════════════════════════════
st.markdown(CSS, unsafe_allow_html=True)
bloquear_traduccion_navegador()

pantalla = ss["pantalla"]
rol = ss["rol"]

if pantalla in PAGINAS_ADMIN and rol != "admin":
    pantalla = ss["pantalla"] = "inicio"
elif pantalla in PAGINAS_CLIENTE and rol != "cliente":
    pantalla = ss["pantalla"] = "inicio"

if pantalla == "inicio":
    pg_inicio()
elif pantalla == "login_cliente":
    pg_login("cliente")
elif pantalla == "login_admin":
    pg_login("admin")
elif pantalla in PAGINAS_ADMIN:
    sidebar_admin()
    avisos_db()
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
elif pantalla == "cliente_inicio":
    avisos_db()
    pg_cliente_inicio()
elif pantalla == "cliente_perfil":
    avisos_db()
    pg_cliente_perfil()
else:
    ss["pantalla"] = "inicio"
    st.rerun()