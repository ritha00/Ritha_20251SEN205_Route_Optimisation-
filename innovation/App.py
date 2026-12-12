"""
Kigali Bus Journey Planner  -  Capstone (Innovation Layer)
==========================================================
Streamlit + Oracle PDB (python-oracledb)

Install:
    pip install streamlit oracledb pandas streamlit-geolocation

Run:
    streamlit run app.py

Connection settings are read from environment variables (or .streamlit/secrets.toml):
    ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN   e.g. localhost:1521/YOUR_PDB_NAME
"""

import base64
import math
import os
import random
import time
from pathlib import Path

import oracledb
import pandas as pd
import streamlit as st

try:
    import requests
except ImportError:
    requests = None

try:
    import folium
    from folium.plugins import PolyLineTextPath
    from streamlit_folium import st_folium
    FOLIUM_OK = True
except ImportError:  # falls back to st.map
    FOLIUM_OK = False

try:
    from streamlit_geolocation import streamlit_geolocation
    GEO_AVAILABLE = True
except ImportError:  # app still works without GPS
    GEO_AVAILABLE = False

# ----------------------------------------------------------------------------
# 1. CONFIGURATION  (edit the names below if your schema uses other column names)
# ----------------------------------------------------------------------------
def _cfg(key, default):
    """Read a setting from st.secrets['oracle'] first, then env vars, then default."""
    try:
        if "oracle" in st.secrets and key in st.secrets["oracle"]:
            return st.secrets["oracle"][key]
    except Exception:
        pass
    return os.getenv(f"ORACLE_{key.upper()}", default)


DB_USER = _cfg("user", "Ritha")
DB_PASSWORD = _cfg("password", "ritha")
DB_DSN = _cfg("dsn", "127.0.0.1:1521/B_20251SEN205_ritha_route_optimisation_db")

# Optional: Oracle thick-mode client (only needed for very old DB versions)
# oracledb.init_oracle_client(lib_dir=r"C:\oracle\instantclient_21_9")

USERS = {  # demo credentials (username: (password, role))
    "Ritha": ("ritha", "admin"),
    "Passenger": ("pass", "user"),
}

BASE_FARE_RWF = 200
FARE_PER_KM_RWF = 100
MINUTES_PER_KM = 3
FAR_AWAY_KM = 25  # warn if GPS position is this far from every stop

# Column mapping (matches your real schema)
ROUTE_SEQ_COL = '"SEQUENCE"'   # ROUTE_STOPS.SEQUENCE (quoted because it is an SQL keyword)
AUDIT_ORDER_COL = "LOG_ID"     # newest-first ordering of AUDIT_LOG

# Phase VI trigger test: a DML statement your trigger is expected to BLOCK / audit.
# Edit it to match the behaviour of your own trigger.
TRIGGER_TEST_SQL = (
    "INSERT INTO ROUTES (ROUTE_ID, AGENCY_ID, ROUTE_SHORT_NAME, ROUTE_LONG_NAME, ROUTE_TYPE, ROUTE_DESC) "
    "VALUES (99999, NULL, 'TEST', 'Trigger test route', 3, 'rolled back')"
)

# Background: put a photo named kigali_night.jpg (or kigali_bg.jpg) in the SAME folder as app.py and it is
# used automatically. If the file is missing, BACKGROUND_URL (Wikimedia Commons
# "Kigali skyline") is used; if that cannot load either, the page stays dark blue.
# Night photos are tried first, in this order, from the folder that contains app.py:
BACKGROUND_FILES = ("kigali_night.jpg", "kigali_night.jpeg", "kigali_night.png",
                    "kigali_bg.jpg", "kigali_bg.jpeg", "kigali_bg.png")
BACKGROUND_URL = "https://commons.wikimedia.org/wiki/Special:FilePath/Kigali_skyline.jpg?width=1800"

APP_VERSION = "v4 - 12 Dec 2026"   # shown in the sidebar so you can tell which file is running

# Draw the bus route along real streets (free OSRM demo server). Falls back to straight lines.
USE_ROAD_ROUTING = True
OSRM_URL = "https://router.project-osrm.org/route/v1/driving"

# Bus tracking
BUS_SPEED_KMH = 20            # same speed as the journey-time rule (1 km = 3 min)
DEFAULT_HEADWAY_SECS = 600    # used when a route has no BUS_SCHEDULES row
LIVE_MAX_AGE_SECS = 120       # BUS_LOCATIONS rows older than this are ignored
REFRESH_SECS = 10             # how often the live tracker refreshes

# ----------------------------------------------------------------------------
# 2. TRANSLATIONS
# ----------------------------------------------------------------------------
LANGUAGES = {"English": "en", "Kinyarwanda": "rw", "Français": "fr"}

TRANSLATIONS = {
    "en": {
        "title": "🚌 Kigali Bus Journey Planner",
        "subtitle": "Plan your trip across Kigali: distance, fare and time.",
        "login": "Login",
        "username": "Username",
        "password": "Password",
        "sign_in": "Sign in",
        "invalid": "Invalid username or password.",
        "welcome": "Welcome",
        "logout": "Logout",
        "language": "Language",
        "tab_planner": "🧭 Journey Planner",
        "tab_security": "🔐 Database Security Test",
        "tab_dashboard": "📊 Admin Dashboard",
        "current_location": "Current location",
        "destination": "Destination",
        "plan": "Plan my journey",
        "swap": "⇅ Swap",
        "find_nearest": "📍 Find My Nearest Stop",
        "geo_hint": "Click the location icon below and allow GPS access in your browser.",
        "geo_missing": "GPS component missing. Run: pip install streamlit-geolocation",
        "nearest_found": "Nearest stop to you: {stop} ({dist:.2f} km away). Set as your current location.",
        "nearest_others": "Other close stops",
        "geo_far": "Your position is {dist:.0f} km from the closest stop, so you may be outside Kigali.",
        "distance": "Distance",
        "total_time": "Total Time",
        "wait_time": "Wait Time",
        "fare": "Fare",
        "km": "km",
        "min": "min",
        "rwf": "RWF",
        "wait_estimated": "Wait time is estimated (no schedule found for this stop).",
        "wait_schedule": "Wait time is based on the bus schedule.",
        "same_stop": "Origin and destination are the same. Please choose different stops.",
        "no_stops": "No bus stops found in the database. Please run the INSERT scripts.",
        "db_error": "Database error",
        "map_title": "🗺️ Route map",
        "map_legend": "🟢 Origin   🔴 Destination   🟦 Route you will use (dark blue = your trip, light blue = where the bus is coming from)   ⬜ Other routes (grey)   🟠 Buses   ⚫ You",
        "coming_from": "The bus is coming from {prev} to your stop {stop}.",
        "starts_here": "This bus route starts at your stop ({stop}).",
        "walk_to_stop": "Walk to your stop: {d:.0f} m",
        "gps_missing": "Tip: press the location icon above to show your position and the walk to your stop on the map.",
        "coord_check": "Stops with missing or unusual coordinates",
        "coord_ok": "All stops have valid Kigali coordinates.",
        "coord_bad": "These stops are ignored by the nearest-stop search or placed in the wrong spot. Fix their LATITUDE/LONGITUDE (Kigali is about -1.95 and 30.06).",
        "your_position": "Your position: {lat:.5f}, {lon:.5f} (accuracy ±{acc:.0f} m)",
        "low_accuracy": "Low accuracy (±{acc:.0f} m). A computer estimates its position from Wi-Fi/IP and can be kilometres off. For a true GPS fix use a phone, or set your location manually below.",
        "manual_pos": "📌 Wrong location? Set it manually",
        "manual_help": "Open Google Maps, right-click the spot where you are, click the two numbers at the top of the menu to copy them, then type them here (the first is Latitude, the second Longitude).",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "use_coords": "Use these coordinates",
         "live_tracker": "🚌 Live bus tracker",
        "next_bus": "Next bus arrives in",
        "buses_running": "Buses on this route",
        "arriving": "Arriving now",
        "source_sim": "Bus positions are simulated from the route schedule (no GPS device connected).",
        "source_live": "Live GPS positions from the BUS_LOCATIONS table.",
        "no_live_route": "No direct route, so there is no bus to track for this journey.",
        "refresh_buses": "🔄 Refresh bus positions",
        "direct_routes": "🚏 Direct routes serving this journey",
        "no_direct": "No direct route found between these stops. You may need to change buses.",
        "stops_between": "stops between",
        "sec_intro": "Tests the Phase VI trigger and shows the audit log.",
        "run_test": "▶ Run trigger test",
        "test_blocked": "✅ Trigger worked: the operation was blocked or rejected.",
        "test_not_blocked": "⚠️ The statement was NOT blocked by the trigger (it was rolled back).",
        "audit_log": "AUDIT_LOG (latest 20)",
        "no_audit": "No audit log entries found.",
        "agencies": "Agencies",
        "routes": "Routes",
        "stops": "Stops",
        "audit_entries": "Audit log entries",
        "routes_per_agency": "Routes per agency",
        "recent_audit": "10 most recent audit log entries",
        "refresh": "🔄 Refresh",
        "no_data": "No data available.",
        "db_status_ok": "Database connected",
        "db_status_fail": "Database unreachable",
    },
    "rw": {
        "title": "🚌 Gahunda y'Urugendo rwa Bisi i Kigali",
        "subtitle": "Tegura urugendo rwawe muri Kigali: intera, amafaranga n'igihe.",
        "login": "Kwinjira",
        "username": "Izina ry'ukoresha",
        "password": "Ijambobanga",
        "sign_in": "Injira",
        "invalid": "Izina cyangwa ijambobanga si byo.",
        "welcome": "Murakaza neza",
        "logout": "Sohoka",
        "language": "Ururimi",
        "tab_planner": "🧭 Gutegura Urugendo",
        "tab_security": "🔐 Igerageza ry'Umutekano w'Ububiko",
        "tab_dashboard": "📊 Ikibaho cy'Umuyobozi",
        "current_location": "Aho uri ubu",
        "destination": "Aho ujya",
        "plan": "Tegura urugendo rwanjye",
        "swap": "⇅ Hindura",
        "find_nearest": "📍 Shaka sitasiyo iri hafi yanjye",
        "geo_hint": "Kanda ku kimenyetso cy'aho uri hasi maze wemere GPS muri browser yawe.",
        "geo_missing": "GPS ntiyabonetse. Koresha: pip install streamlit-geolocation",
        "nearest_found": "Sitasiyo iri hafi yawe: {stop} ({dist:.2f} km). Yashyizwe nk'aho uri ubu.",
        "nearest_others": "Izindi sitasiyo ziri hafi",
        "geo_far": "Aho uri hari kure ya sitasiyo ya hafi ho {dist:.0f} km, ushobora kuba uri hanze ya Kigali.",
        "distance": "Intera",
        "total_time": "Igihe cyose",
        "wait_time": "Igihe cyo gutegereza",
        "fare": "Ikiguzi",
        "km": "km",
        "min": "iminota",
        "rwf": "RWF",
        "wait_estimated": "Igihe cyo gutegereza ni igereranyo (nta gahunda ya bisi yabonetse kuri iyi sitasiyo).",
        "wait_schedule": "Igihe cyo gutegereza gishingiye ku gahunda ya bisi.",
        "same_stop": "Aho uri n'aho ujya ni hamwe. Hitamo sitasiyo zitandukanye.",
        "no_stops": "Nta sitasiyo zabonetse mu bubiko. Koresha INSERT scripts.",
        "db_error": "Ikibazo cy'ububiko",
        "map_title": "🗺️ Ikarita y'urugendo",
        "map_legend": "🟢 Aho uhagurukira   🔴 Aho ujya   🟦 Inzira uzakoresha (ubururu bwijimye = urugendo rwawe, ubururu bworoshye = aho bisi iturutse)   ⬜ Izindi nzira (imvi)   🟠 Bisi   ⚫ Wowe",
        "coming_from": "Bisi iturutse kuri {prev} igana kuri sitasiyo yawe {stop}.",
        "starts_here": "Iyi nzira ya bisi itangirira kuri sitasiyo yawe ({stop}).",
        "walk_to_stop": "Genda n'amaguru kuri sitasiyo yawe: {d:.0f} m",
        "gps_missing": "Inama: kanda ku kimenyetso cy'aho uri hejuru kugira ngo wibone ku ikarita.",
        "coord_check": "Sitasiyo zidafite koordinate cyangwa zifite izidasanzwe",
        "coord_ok": "Sitasiyo zose zifite koordinate zemewe za Kigali.",
        "coord_bad": "Izi sitasiyo ntizibarwa mu gushaka iri hafi cyangwa ziri ahantu hadakwiye. Zikosore LATITUDE/LONGITUDE (Kigali iri hafi ya -1.95 na 30.06).",
        "your_position": "Aho uri: {lat:.5f}, {lon:.5f} (ukuri ±{acc:.0f} m)",
        "low_accuracy": "Ukuri ni guke (±{acc:.0f} m). Mudasobwa ibara aho uri hakoreshejwe Wi-Fi/IP, bishobora kuba atari byo kugeza ku bilometero. Koresha telefone ifite GPS, cyangwa wandike aho uri intoki hasi.",
        "manual_pos": "📌 Aho uri si ho? Hashyire intoki",
        "manual_help": "Fungura Google Maps, kanda iburyo aho uri, ukande imibare ibiri iri hejuru kugira ngo ukope, hanyuma uyandike hano (uwa mbere ni Latitude, uwa kabiri ni Longitude).",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "use_coords": "Koresha izi koordinate",
         "live_tracker": "🚌 Gukurikirana bisi uko iri",
        "next_bus": "Bisi ikurikira iraza mu",
        "buses_running": "Bisi ziri muri iyi nzira",
        "arriving": "Igeze",
        "source_sim": "Aho bisi ziri ni igereranyo gishingiye ku gahunda y'inzira (nta GPS ihujwe).",
        "source_live": "Aho bisi ziri hakurikijwe GPS nyayo (ishyirwa muri BUS_LOCATIONS).",
        "no_live_route": "Nta nzira itaziguye, nta bisi yo gukurikirana kuri uru rugendo.",
        "refresh_buses": "🔄 Vugurura aho bisi ziri",
        "direct_routes": "🚏 Inzira zitaziguye zikorera uru rugendo",
        "no_direct": "Nta nzira itaziguye yabonetse hagati y'izi sitasiyo. Ushobora guhindura bisi.",
        "stops_between": "sitasiyo hagati",
        "sec_intro": "Igerageza trigger ya Phase VI kandi yerekana AUDIT_LOG.",
        "run_test": "▶ Tangira igerageza rya trigger",
        "test_blocked": "✅ Trigger yakoze: igikorwa cyahagaritswe.",
        "test_not_blocked": "⚠️ Trigger ntiyahagaritse igikorwa (cyasubijwe inyuma).",
        "audit_log": "AUDIT_LOG (20 za nyuma)",
        "no_audit": "Nta nyandiko zibonetse muri audit log.",
        "agencies": "Ibigo",
        "routes": "Inzira",
        "stops": "Sitasiyo",
        "audit_entries": "Inyandiko za audit log",
        "routes_per_agency": "Inzira kuri buri kigo",
        "recent_audit": "Inyandiko 10 za audit log za vuba",
        "refresh": "🔄 Vugurura",
        "no_data": "Nta makuru abonetse.",
        "db_status_ok": "Ububiko burakora",
        "db_status_fail": "Ububiko ntibugerwaho",
    },
    "fr": {
        "title": "🚌 Planificateur de Trajet en Bus - Kigali",
        "subtitle": "Planifiez votre trajet à Kigali : distance, tarif et durée.",
        "login": "Connexion",
        "username": "Nom d'utilisateur",
        "password": "Mot de passe",
        "sign_in": "Se connecter",
        "invalid": "Nom d'utilisateur ou mot de passe invalide.",
        "welcome": "Bienvenue",
        "logout": "Déconnexion",
        "language": "Langue",
        "tab_planner": "🧭 Planificateur",
        "tab_security": "🔐 Test de sécurité de la base",
        "tab_dashboard": "📊 Tableau de bord admin",
        "current_location": "Position actuelle",
        "destination": "Destination",
        "plan": "Planifier mon trajet",
        "swap": "⇅ Inverser",
        "find_nearest": "📍 Trouver mon arrêt le plus proche",
        "geo_hint": "Cliquez sur l'icône de localisation ci-dessous et autorisez le GPS dans votre navigateur.",
        "geo_missing": "Composant GPS manquant. Exécutez : pip install streamlit-geolocation",
        "nearest_found": "Arrêt le plus proche : {stop} ({dist:.2f} km). Défini comme position actuelle.",
        "nearest_others": "Autres arrêts proches",
        "geo_far": "Votre position est à {dist:.0f} km de l'arrêt le plus proche : vous êtes peut-être hors de Kigali.",
        "distance": "Distance",
        "total_time": "Durée totale",
        "wait_time": "Temps d'attente",
        "fare": "Tarif",
        "km": "km",
        "min": "min",
        "rwf": "RWF",
        "wait_estimated": "Temps d'attente estimé (aucun horaire trouvé pour cet arrêt).",
        "wait_schedule": "Temps d'attente basé sur l'horaire des bus.",
        "same_stop": "Le départ et la destination sont identiques. Choisissez des arrêts différents.",
        "no_stops": "Aucun arrêt trouvé dans la base. Exécutez les scripts INSERT.",
        "db_error": "Erreur de base de données",
        "map_title": "🗺️ Carte du trajet",
        "map_legend": "🟢 Départ   🔴 Destination   🟦 Ligne utilisée (bleu foncé = votre trajet, bleu clair = d'où vient le bus)   ⬜ Autres lignes (gris)   🟠 Bus   ⚫ Vous",
        "coming_from": "Le bus vient de {prev} vers votre arrêt {stop}.",
        "starts_here": "Cette ligne commence à votre arrêt ({stop}).",
        "walk_to_stop": "À pied jusqu'à votre arrêt : {d:.0f} m",
        "gps_missing": "Astuce : appuyez sur l'icône de localisation ci-dessus pour voir votre position sur la carte.",
        "coord_check": "Arrêts aux coordonnées manquantes ou inhabituelles",
        "coord_ok": "Tous les arrêts ont des coordonnées valides pour Kigali.",
        "coord_bad": "Ces arrêts sont ignorés par la recherche du plus proche ou mal placés. Corrigez leur LATITUDE/LONGITUDE (Kigali : environ -1.95 et 30.06).",
        "your_position": "Votre position : {lat:.5f}, {lon:.5f} (précision ±{acc:.0f} m)",
        "low_accuracy": "Précision faible (±{acc:.0f} m). Un ordinateur estime sa position via Wi-Fi/IP et peut se tromper de plusieurs km. Pour un vrai GPS, utilisez un téléphone ou saisissez votre position ci-dessous.",
        "manual_pos": "📌 Mauvaise position ? La saisir manuellement",
        "manual_help": "Ouvrez Google Maps, faites un clic droit à l'endroit où vous êtes, cliquez sur les deux nombres en haut du menu pour les copier, puis saisissez-les ici (le premier est la latitude, le second la longitude).",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "use_coords": "Utiliser ces coordonnées",
         "live_tracker": "🚌 Suivi des bus en direct",
        "next_bus": "Prochain bus dans",
        "buses_running": "Bus sur cette ligne",
        "arriving": "Arrive maintenant",
        "source_sim": "Les positions des bus sont simulées d'après l'horaire de la ligne (aucun GPS connecté).",
        "source_live": "Positions GPS en direct depuis la table BUS_LOCATIONS.",
        "no_live_route": "Aucune ligne directe : aucun bus à suivre pour ce trajet.",
        "refresh_buses": "🔄 Actualiser les bus",
        "direct_routes": "🚏 Lignes directes pour ce trajet",
        "no_direct": "Aucune ligne directe entre ces arrêts. Une correspondance peut être nécessaire.",
        "stops_between": "arrêts entre",
        "sec_intro": "Teste le déclencheur de la Phase VI et affiche le journal d'audit.",
        "run_test": "▶ Lancer le test du trigger",
        "test_blocked": "✅ Le trigger a fonctionné : l'opération a été bloquée.",
        "test_not_blocked": "⚠️ L'opération n'a PAS été bloquée par le trigger (annulée par rollback).",
        "audit_log": "AUDIT_LOG (20 derniers)",
        "no_audit": "Aucune entrée dans le journal d'audit.",
        "agencies": "Agences",
        "routes": "Lignes",
        "stops": "Arrêts",
        "audit_entries": "Entrées d'audit",
        "routes_per_agency": "Lignes par agence",
        "recent_audit": "10 dernières entrées du journal d'audit",
        "refresh": "🔄 Actualiser",
        "no_data": "Aucune donnée disponible.",
        "db_status_ok": "Base de données connectée",
        "db_status_fail": "Base de données inaccessible",
    },
}


def t(key: str) -> str:
    lang = st.session_state.get("lang", "en")
    return TRANSLATIONS.get(lang, TRANSLATIONS["en"]).get(key, TRANSLATIONS["en"].get(key, key))


# ----------------------------------------------------------------------------
# 3. PAGE SETUP + STYLING (photo background, dark overlay, text shadows)
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Kigali Bus Journey Planner", page_icon="🚌", layout="wide")


@st.cache_resource(show_spinner=False)
def get_background():
    """Local kigali_night.jpg / kigali_bg.jpg (embedded) if present, else the online photo."""
    for name in BACKGROUND_FILES:
        path = Path(__file__).with_name(name)
        if path.exists():
            ext = path.suffix.lower().lstrip(".")
            mime = "jpeg" if ext in ("jpg", "jpeg") else ext
            return f"data:image/{mime};base64,{base64.b64encode(path.read_bytes()).decode()}", name
    return BACKGROUND_URL, "online photo (no local file found)"


BG_URI, BG_LABEL = get_background()

CSS = """
<style>
.stApp {
    background:
        linear-gradient(rgba(0,0,0,0.40), rgba(0,0,0,0.40)),
        url("__BG__") center / cover fixed no-repeat,
        #101820;
}
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp label, .stApp .stMarkdown, .stApp .stCaption,
.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stMetricLabel"], .stApp [data-testid="stMetricValue"],
.stApp .stTabs [data-baseweb="tab"] p {
    color: #ffffff !important;
    text-shadow: 2px 2px 6px rgba(0,0,0,0.95);
}
[data-testid="stMetric"] {
    background: rgba(0,0,0,0.55);
    border: 1px solid rgba(255,255,255,0.18);
    border-radius: 14px;
    padding: 16px 18px;
}
[data-testid="stHeader"] { background: transparent; }
</style>
""".replace("__BG__", BG_URI)
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# 4. DATABASE HELPERS
# ----------------------------------------------------------------------------
def get_connection():
    return oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=DB_DSN)


def run_query(sql: str, params=None):
    """Run a SELECT. Returns (DataFrame, error_message_or_None)."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params or {})
                cols = [c[0] for c in cur.description]
                rows = cur.fetchall()
        return pd.DataFrame(rows, columns=cols), None
    except Exception as exc:  # noqa: BLE001
        return pd.DataFrame(), str(exc)


@st.cache_data(ttl=300, show_spinner=False)
def load_stops() -> pd.DataFrame:
    """All bus stops that have coordinates. Raises on DB error (so errors aren't cached)."""
    df, err = run_query(
        "SELECT STOP_ID, STOP_NAME, LATITUDE, LONGITUDE FROM BUS_STOPS "
        "WHERE LATITUDE IS NOT NULL AND LONGITUDE IS NOT NULL ORDER BY STOP_NAME"
    )
    if err:
        raise RuntimeError(err)
    df["LATITUDE"] = pd.to_numeric(df["LATITUDE"])
    df["LONGITUDE"] = pd.to_numeric(df["LONGITUDE"])
    return df.drop_duplicates(subset="STOP_NAME").reset_index(drop=True)


def check_db() -> bool:
    df, err = run_query("SELECT 1 FROM DUAL")
    return err is None


# ----------------------------------------------------------------------------
# 5. CALCULATION HELPERS
# ----------------------------------------------------------------------------
def haversine(lat1, lon1, lat2, lon2) -> float:
    """Great-circle distance in kilometres."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_stops(lat, lon, stops: pd.DataFrame, n=3) -> pd.DataFrame:
    df = stops.copy()
    df["DIST_KM"] = df.apply(lambda r: haversine(lat, lon, r["LATITUDE"], r["LONGITUDE"]), axis=1)
    return df.sort_values("DIST_KM").head(n).reset_index(drop=True)


def calc_fare(km: float) -> int:
    return int(round(BASE_FARE_RWF + FARE_PER_KM_RWF * km))


def calc_journey_time(km: float) -> int:
    return int(round(km * MINUTES_PER_KM))


def get_wait_time(stop_id):
    """Expected wait (minutes) = half the average headway of routes serving this stop."""
    sql = """
        SELECT AVG(bs.HEADWAY_SECS) AS H
        FROM BUS_SCHEDULES bs
        JOIN ROUTE_STOPS rs ON rs.ROUTE_ID = bs.ROUTE_ID
        WHERE rs.STOP_ID = :sid AND bs.HEADWAY_SECS IS NOT NULL
    """
    df, err = run_query(sql, {"sid": int(stop_id)})
    if err is None and not df.empty and pd.notna(df.iloc[0, 0]):
        return max(1, int(round(float(df.iloc[0, 0]) / 60 / 2))), False
    return random.randint(3, 15), True


def get_direct_routes(origin_id, dest_id) -> pd.DataFrame:
    sql = f"""
        SELECT r.ROUTE_ID, r.ROUTE_SHORT_NAME, r.ROUTE_LONG_NAME,
               o.{ROUTE_SEQ_COL} AS FROM_SEQ, d.{ROUTE_SEQ_COL} AS TO_SEQ
        FROM ROUTE_STOPS o
        JOIN ROUTE_STOPS d ON d.ROUTE_ID = o.ROUTE_ID
        JOIN ROUTES r      ON r.ROUTE_ID = o.ROUTE_ID
        WHERE o.STOP_ID = :o AND d.STOP_ID = :d
        ORDER BY ABS(d.{ROUTE_SEQ_COL} - o.{ROUTE_SEQ_COL})
    """
    df, err = run_query(sql, {"o": int(origin_id), "d": int(dest_id)})
    return df if err is None else pd.DataFrame()


def get_stops_on_route(route_id, seq_a, seq_b) -> pd.DataFrame:
    lo, hi = sorted([int(seq_a), int(seq_b)])
    sql = f"""
        SELECT s.STOP_ID, s.STOP_NAME, s.LATITUDE, s.LONGITUDE, rs.{ROUTE_SEQ_COL} AS SEQ
        FROM ROUTE_STOPS rs JOIN BUS_STOPS s ON s.STOP_ID = rs.STOP_ID
        WHERE rs.ROUTE_ID = :rid AND rs.{ROUTE_SEQ_COL} BETWEEN :lo AND :hi
        ORDER BY rs.{ROUTE_SEQ_COL}
    """
    df, err = run_query(sql, {"rid": int(route_id), "lo": lo, "hi": hi})
    if err or df.empty:
        return pd.DataFrame()
    df["LATITUDE"] = pd.to_numeric(df["LATITUDE"])
    df["LONGITUDE"] = pd.to_numeric(df["LONGITUDE"])
    return df


# ----------------------------------------------------------------------------
# 5b. BUS TRACKING (live GPS table if available, otherwise simulation)
# ----------------------------------------------------------------------------
def get_route_path(route_id, reverse=False) -> pd.DataFrame:
    """All stops of a route in the direction of travel."""
    order = "DESC" if reverse else "ASC"
    sql = f"""
        SELECT s.STOP_ID, s.STOP_NAME, s.LATITUDE, s.LONGITUDE, rs.{ROUTE_SEQ_COL} AS SEQ
        FROM ROUTE_STOPS rs JOIN BUS_STOPS s ON s.STOP_ID = rs.STOP_ID
        WHERE rs.ROUTE_ID = :rid AND s.LATITUDE IS NOT NULL AND s.LONGITUDE IS NOT NULL
        ORDER BY rs.{ROUTE_SEQ_COL} {order}
    """
    df, err = run_query(sql, {"rid": int(route_id)})
    if err or df.empty:
        return pd.DataFrame()
    df["LATITUDE"] = pd.to_numeric(df["LATITUDE"])
    df["LONGITUDE"] = pd.to_numeric(df["LONGITUDE"])
    return df.reset_index(drop=True)


def get_route_headway(route_id) -> int:
    df, err = run_query(
        "SELECT AVG(HEADWAY_SECS) FROM BUS_SCHEDULES WHERE ROUTE_ID = :rid AND HEADWAY_SECS IS NOT NULL",
        {"rid": int(route_id)},
    )
    if err is None and not df.empty and pd.notna(df.iloc[0, 0]) and float(df.iloc[0, 0]) > 0:
        return int(float(df.iloc[0, 0]))
    return DEFAULT_HEADWAY_SECS


def get_live_buses(route_id):
    """Fresh rows from BUS_LOCATIONS (optional table). Returns a DataFrame or None."""
    df, err = run_query(
        "SELECT BUS_ID, LATITUDE, LONGITUDE FROM BUS_LOCATIONS "
        "WHERE ROUTE_ID = :rid AND UPDATED_AT > SYSTIMESTAMP - NUMTODSINTERVAL(:age, 'SECOND')",
        {"rid": int(route_id), "age": LIVE_MAX_AGE_SECS},
    )
    if err or df.empty:
        return None
    df["LATITUDE"] = pd.to_numeric(df["LATITUDE"])
    df["LONGITUDE"] = pd.to_numeric(df["LONGITUDE"])
    return df


def cumulative_km(points):
    cum = [0.0]
    for (a_lat, a_lon), (b_lat, b_lon) in zip(points, points[1:]):
        cum.append(cum[-1] + haversine(a_lat, a_lon, b_lat, b_lon))
    return cum


def position_at(points, cum, dist_km):
    """Point located dist_km along the polyline."""
    if dist_km <= 0:
        return points[0]
    for i in range(1, len(points)):
        if dist_km <= cum[i]:
            seg = cum[i] - cum[i - 1]
            f = 0 if seg == 0 else (dist_km - cum[i - 1]) / seg
            return (points[i - 1][0] + f * (points[i][0] - points[i - 1][0]),
                    points[i - 1][1] + f * (points[i][1] - points[i - 1][1]))
    return points[-1]


def simulate_buses(points, headway_secs, origin_idx, now=None):
    """Buses leave the first stop every headway_secs and drive at BUS_SPEED_KMH.
    Returns (list of bus dicts, seconds until the next bus reaches the origin stop)."""
    now = time.time() if now is None else now
    cum = cumulative_km(points)
    speed = BUS_SPEED_KMH / 3600.0  # km per second
    trip_secs = cum[-1] / speed if speed else 0
    latest = int(now // headway_secs)
    buses = []
    for i in range(int(trip_secs // headway_secs) + 2):
        dep = (latest - i) * headway_secs
        elapsed = now - dep
        if 0 <= elapsed <= trip_secs:
            dist = elapsed * speed
            lat, lon = position_at(points, cum, dist)
            buses.append({"name": f"BUS-{(dep // headway_secs) % 90 + 10:.0f}",
                          "lat": lat, "lon": lon, "dist_km": dist})
    d_origin = cum[origin_idx]
    etas = [(d_origin - b["dist_km"]) / speed for b in buses if b["dist_km"] <= d_origin]
    etas.append(((latest + 1) * headway_secs - now) + d_origin / speed)
    return buses, min(etas)


def eta_from_live(points, origin_idx, live_df):
    """Seconds until the nearest approaching live bus reaches the origin stop."""
    cum = cumulative_km(points)
    speed = BUS_SPEED_KMH / 3600.0
    best = None
    for _, b in live_df.iterrows():
        idx = min(range(len(points)), key=lambda i: haversine(b["LATITUDE"], b["LONGITUDE"], *points[i]))
        if cum[idx] <= cum[origin_idx]:
            eta = (cum[origin_idx] - cum[idx]) / speed
            best = eta if best is None else min(best, eta)
    return best


@st.cache_data(ttl=86400, show_spinner=False)
def road_segment(lat1, lon1, lat2, lon2):
    """Street geometry between two stops (OSRM). Raises on failure, so failures are not cached."""
    url = f"{OSRM_URL}/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson"
    resp = requests.get(url, timeout=4)
    resp.raise_for_status()
    coords = resp.json()["routes"][0]["geometry"]["coordinates"]
    return [(c[1], c[0]) for c in coords]


def build_dense_path(path_df):
    """Route polyline following the streets. Returns (points [(lat, lon)], index of each stop in points)."""
    stops = list(zip(path_df["LATITUDE"], path_df["LONGITUDE"]))
    dense, stop_idx = [stops[0]], [0]
    for a, b in zip(stops, stops[1:]):
        seg = None
        if USE_ROAD_ROUTING and requests is not None:
            try:
                seg = road_segment(round(a[0], 6), round(a[1], 6), round(b[0], 6), round(b[1], 6))
            except Exception:  # noqa: BLE001 - offline / server busy: use a straight line
                seg = None
        if seg and len(seg) > 2:
            dense.extend(seg[1:-1])
        dense.append(b)
        stop_idx.append(len(dense) - 1)
    return dense, stop_idx


@st.cache_data(ttl=300, show_spinner=False)
def load_all_routes():
    """Every route as a list of [lon, lat] (stop to stop) with its ROUTE_ID, for the grey background lines."""
    df, err = run_query(
        f"SELECT rs.ROUTE_ID, rs.{ROUTE_SEQ_COL} AS SEQ, s.LATITUDE, s.LONGITUDE "
        f"FROM ROUTE_STOPS rs JOIN BUS_STOPS s ON s.STOP_ID = rs.STOP_ID "
        f"WHERE s.LATITUDE IS NOT NULL AND s.LONGITUDE IS NOT NULL "
        f"ORDER BY rs.ROUTE_ID, rs.{ROUTE_SEQ_COL}"
    )
    if err:
        raise RuntimeError(err)
    out = []
    for rid, g in df.groupby("ROUTE_ID"):
        coords = [[float(r["LONGITUDE"]), float(r["LATITUDE"])] for _, r in g.iterrows()]
        if len(coords) > 1:
            out.append({"route_id": int(rid), "path": coords})
    return out


def approach_path(pts, cum, origin_idx, bus_dist):
    """[[lon, lat], ...] from the approaching bus (or the route start) to the origin stop."""
    d_origin = cum[origin_idx]
    start_dist = max(0.0, bus_dist) if bus_dist is not None else 0.0
    lat, lon = position_at(pts, cum, start_dist)
    line = [[lon, lat]]
    for i in range(len(pts)):
        if start_dist < cum[i] < d_origin:
            line.append([pts[i][1], pts[i][0]])
    line.append([pts[origin_idx][1], pts[origin_idx][0]])
    return line


def draw_map(dense, stop_idx, path_df, o, d, buses, gps, gps_acc, approach, other_routes, jkey):
    """Leaflet map on OpenStreetMap. Grey = other routes, blue = the route you will use."""
    import html as _html

    stops = []
    if not path_df.empty:
        for i, s in path_df.iterrows():
            label = f"Start: {s['STOP_NAME']}" if i == 0 else s["STOP_NAME"]
            stops.append({"sid": s["STOP_ID"], "lat": s["LATITUDE"], "lon": s["LONGITUDE"], "name": label,
                          "color": "#FFFFFF", "radius": 6})
    for stop, color in ((o, "#00C853"), (d, "#FF1744")):
        stops = [x for x in stops if x["sid"] != stop["STOP_ID"]]
        stops.append({"sid": stop["STOP_ID"], "lat": stop["LATITUDE"], "lon": stop["LONGITUDE"],
                      "name": stop["STOP_NAME"], "color": color, "radius": 10})

    view_pts = [(x["lat"], x["lon"]) for x in stops] + [(b["lat"], b["lon"]) for b in buses]
    if gps and haversine(gps[0], gps[1], o["LATITUDE"], o["LONGITUDE"]) < 15:
        view_pts.append((gps[0], gps[1]))  # a far-away position would zoom the map out too much

    if not FOLIUM_OK:
        st.warning("Map library missing. Run:  pip install folium streamlit-folium")
        pts = view_pts + ([(gps[0], gps[1])] if gps else [])
        st.map(pd.DataFrame(pts, columns=["lat", "lon"]))
        return

    # keep the user's own pan/zoom between automatic refreshes of the same journey
    view = st.session_state.get("map_view")
    if view and view.get("jkey") == jkey:
        m = folium.Map(location=view["center"], zoom_start=view["zoom"], tiles=None, control_scale=True)
    else:
        m = folium.Map(location=view_pts[0], zoom_start=14, tiles=None, control_scale=True)
        lats = [p[0] for p in view_pts]
        lons = [p[1] for p in view_pts]
        m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(40, 40))
    folium.TileLayer("OpenStreetMap", name="Street map").add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Street Map", name="Alternative street map", show=False).add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery", name="Satellite", show=False).add_to(m)

    def line(coords, color, weight, tip=None, dash=None):
        return folium.PolyLine(coords, color=color, weight=weight, opacity=1, tooltip=tip,
                               dash_array=dash, line_cap="round", line_join="round").add_to(m)

    for r in other_routes:                                            # other routes: thin grey
        line([(lat, lon) for lon, lat in r["path"]], "#9E9E9E", 3, "Other route")
    if dense:
        line(dense, "#FFFFFF", 11)                                      # route to be used: blue with white edge
        line(dense, "#1E88E5", 6, "Route you will use")
        if approach and len(approach) > 1:                              # where the bus is coming from
            ap = [(lat, lon) for lon, lat in approach]
            line(ap, "#FFFFFF", 13)
            line(ap, "#4FC3F7", 8, "Bus approaching your stop")
        ids = path_df["STOP_ID"].tolist()
        if o["STOP_ID"] in ids and d["STOP_ID"] in ids:                  # your trip: dark blue + arrows
            a_i, b_i = sorted([stop_idx[ids.index(o["STOP_ID"])], stop_idx[ids.index(d["STOP_ID"])]])
            seg = dense[a_i:b_i + 1]
            line(seg, "#FFFFFF", 14)
            trip = line(seg, "#0D47A1", 9, "Your journey")
            PolyLineTextPath(trip, "     ►     ", repeat=True, offset=7,
                             attributes={"fill": "#FFFFFF", "font-weight": "bold", "font-size": "16"}).add_to(m)
    else:
        line([(o["LATITUDE"], o["LONGITUDE"]), (d["LATITUDE"], d["LONGITUDE"])], "#1E88E5", 5, "Straight line")

    if gps:                                                             # walk from your position to the stop
        line([(gps[0], gps[1]), (o["LATITUDE"], o["LONGITUDE"])], "#555555", 3, "Walk to your stop", "6,8")

    label_css = ("font-size:12px;font-weight:600;color:#111;background:rgba(255,255,255,.88);"
                 "padding:1px 5px;border-radius:3px;white-space:nowrap;border:1px solid #888;"
                 "transform:translate(12px,-10px);display:inline-block")
    for x in stops:
        name = _html.escape(str(x["name"]))
        folium.CircleMarker((x["lat"], x["lon"]), radius=x["radius"], color="#000000", weight=2, fill=True,
                            fill_color=x["color"], fill_opacity=1, tooltip=name).add_to(m)
        folium.Marker((x["lat"], x["lon"]), icon=folium.DivIcon(
            html=f'<div style="{label_css}">{name}</div>', icon_size=(0, 0))).add_to(m)
    for b in buses:
        name = _html.escape(str(b["name"]))
        folium.Marker((b["lat"], b["lon"]), tooltip=name, icon=folium.DivIcon(
            html=('<div style="font-size:24px;line-height:24px;filter:drop-shadow(0 0 2px #000)">🚌</div>'
                  f'<div style="{label_css};color:#A04600;margin-top:-4px">{name}</div>'),
            icon_size=(26, 26), icon_anchor=(13, 13))).add_to(m)
    if gps:
        if gps_acc:
            folium.Circle((gps[0], gps[1]), radius=float(gps_acc), color="#333333", weight=1,
                          fill=True, fill_opacity=0.08, tooltip=f"GPS accuracy ±{float(gps_acc):.0f} m").add_to(m)
        folium.CircleMarker((gps[0], gps[1]), radius=8, color="#FFFFFF", weight=3, fill=True,
                            fill_color="#212121", fill_opacity=1, tooltip="You").add_to(m)
        folium.Marker((gps[0], gps[1]), icon=folium.DivIcon(
            html=f'<div style="{label_css}">You</div>', icon_size=(0, 0))).add_to(m)

    folium.LayerControl(collapsed=True).add_to(m)
    out = st_folium(m, height=560, use_container_width=True, key="route_map",
                    returned_objects=["center", "zoom"])
    if out and out.get("center") and out.get("zoom"):
        st.session_state["map_view"] = {"jkey": jkey, "zoom": out["zoom"],
                                        "center": [out["center"]["lat"], out["center"]["lng"]]}


def render_live_section():
    """Bus ETA + map. Runs as a fragment, so it refreshes every few seconds on its own."""
    j = st.session_state.get("journey")
    if not j:
        return
    st.subheader(t("live_tracker"))
    path_df = j["path"]
    gps = st.session_state.get("last_coords")   # latest position from "Find My Nearest Stop"
    buses, eta, live, approach = [], None, False, None
    dense, stop_idx = [], []

    try:
        other_routes = [r for r in load_all_routes() if r["route_id"] != j["route_id"]]
    except Exception:  # noqa: BLE001
        other_routes = []

    if path_df.empty:
        st.info(t("no_live_route"))
    else:
        dense, stop_idx = build_dense_path(path_df)
        cum = cumulative_km(dense)
        speed = BUS_SPEED_KMH / 3600.0
        origin_pos = int(path_df.index[path_df["STOP_ID"] == j["o"]["STOP_ID"]][0])
        origin_idx = stop_idx[origin_pos]
        d_origin = cum[origin_idx]

        live_df = get_live_buses(j["route_id"])
        if live_df is not None:
            live = True
            for _, r in live_df.iterrows():
                idx = min(range(len(dense)), key=lambda i: haversine(r["LATITUDE"], r["LONGITUDE"], *dense[i]))
                buses.append({"name": str(r["BUS_ID"]), "lat": r["LATITUDE"], "lon": r["LONGITUDE"],
                              "dist_km": cum[idx]})
        else:
            buses, eta = simulate_buses(dense, j["headway"], origin_idx)

        behind = [b for b in buses if b["dist_km"] <= d_origin]
        nearest = max(behind, key=lambda b: b["dist_km"]) if behind else None
        if live:
            eta = (d_origin - nearest["dist_km"]) / speed if nearest else None
        bus_dist = nearest["dist_km"] if nearest else None
        approach = approach_path(dense, cum, origin_idx, bus_dist)

        c1, c2 = st.columns(2)
        if eta is None:
            c1.metric(t("next_bus"), "—")
        elif eta < 45:
            c1.metric(t("next_bus"), t("arriving"))
        else:
            c1.metric(t("next_bus"), f"{int(round(eta / 60))} {t('min')}")
        c2.metric(t("buses_running"), len(buses))

        stop_name = j["o"]["STOP_NAME"]
        if origin_pos == 0:
            st.info(t("starts_here").format(stop=stop_name))
        else:
            stop_cum = [cum[i] for i in stop_idx]
            prev_i = max([i for i, dist in enumerate(stop_cum) if dist <= (bus_dist or 0.0)] or [0])
            st.info(t("coming_from").format(prev=path_df.loc[prev_i, "STOP_NAME"], stop=stop_name))
        st.caption(t("source_live") if live else t("source_sim"))

    if gps:
        walk_m = haversine(gps[0], gps[1], j["o"]["LATITUDE"], j["o"]["LONGITUDE"]) * 1000
        st.caption(t("walk_to_stop").format(d=walk_m))
    else:
        st.caption(t("gps_missing"))

    jkey = f"{j['o']['STOP_ID']}-{j['d']['STOP_ID']}"
    draw_map(dense, stop_idx, path_df, j["o"], j["d"], buses, gps, st.session_state.get("gps_acc"),
             approach, other_routes, jkey)
    st.caption(t("map_legend"))
    if not FRAGMENT_OK:
        st.button(t("refresh_buses"))


FRAGMENT_OK = False
if hasattr(st, "fragment"):
    try:
        render_live_section = st.fragment(run_every=REFRESH_SECS)(render_live_section)
        FRAGMENT_OK = True
    except TypeError:
        pass


# ----------------------------------------------------------------------------
# 6. LOGIN + SIDEBAR
# ----------------------------------------------------------------------------
st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("role", None)
st.session_state.setdefault("user", None)
st.session_state.setdefault("lang", "en")

with st.sidebar:
    chosen = st.selectbox(
        "🌐 Language / Ururimi / Langue",
        list(LANGUAGES.keys()),
        index=list(LANGUAGES.values()).index(st.session_state["lang"]),
    )
    if LANGUAGES[chosen] != st.session_state["lang"]:
        st.session_state["lang"] = LANGUAGES[chosen]
        st.rerun()

    if st.session_state["logged_in"]:
        st.success(f"{t('welcome')}, {st.session_state['user']} ({st.session_state['role']})")
        if st.button(t("logout")):
            for k in ("logged_in", "role", "user", "journey", "last_coords", "nearest_info", "gps_raw", "gps_acc", "map_view"):
                st.session_state.pop(k, None)
            st.rerun()
        if check_db():
            st.caption(f"🟢 {t('db_status_ok')}")
        else:
            st.caption(f"🔴 {t('db_status_fail')}")

st.title(t("title"))
st.caption(t("subtitle"))

if not st.session_state["logged_in"]:
    with st.form("login_form"):
        st.subheader(t("login"))
        u = st.text_input(t("username"))
        p = st.text_input(t("password"), type="password")
        submitted = st.form_submit_button(t("sign_in"))
    if submitted:
        if u in USERS and USERS[u][0] == p:
            st.session_state.update(logged_in=True, user=u, role=USERS[u][1])
            st.rerun()
        else:
            st.error(t("invalid"))
    st.stop()

is_admin = st.session_state["role"] == "admin"


# ----------------------------------------------------------------------------
# 7. TAB: JOURNEY PLANNER
# ----------------------------------------------------------------------------
def render_planner():
    try:
        stops = load_stops()
    except Exception as exc:  # noqa: BLE001
        st.error(f"{t('db_error')}: {exc}")
        return
    if stops.empty:
        st.warning(t("no_stops"))
        return

    names = stops["STOP_NAME"].tolist()
    st.session_state.setdefault("origin_name", names[0])
    st.session_state.setdefault("dest_name", names[min(1, len(names) - 1)])
    # guard against stale selections after data changes
    for key in ("origin_name", "dest_name"):
        if st.session_state[key] not in names:
            st.session_state[key] = names[0]

    # ---- Nearest stop via GPS ----------------------------------------------
    st.subheader(t("find_nearest"))

    def apply_position(lat, lon):
        close = nearest_stops(lat, lon, stops, n=4)
        best = close.iloc[0]
        st.session_state["last_coords"] = (lat, lon)
        st.session_state["origin_name"] = best["STOP_NAME"]
        st.session_state["nearest_info"] = {
            "stop": best["STOP_NAME"],
            "dist": float(best["DIST_KM"]),
            "others": close.iloc[1:][["STOP_NAME", "DIST_KM"]].values.tolist(),
        }

    if GEO_AVAILABLE:
        st.caption(t("geo_hint"))
        loc = streamlit_geolocation()
        if loc and loc.get("latitude") is not None and loc.get("longitude") is not None:
            raw = (float(loc["latitude"]), float(loc["longitude"]))
            if st.session_state.get("gps_raw") != raw:   # a new GPS fix
                st.session_state["gps_raw"] = raw
                st.session_state["gps_acc"] = loc.get("accuracy")
                apply_position(*raw)
    else:
        st.info(t("geo_missing"))

    with st.expander(t("manual_pos")):
        st.caption(t("manual_help"))
        base = st.session_state.get("last_coords", (-1.9441, 30.0619))
        mc1, mc2 = st.columns(2)
        m_lat = mc1.number_input(t("latitude"), value=float(base[0]), format="%.6f")
        m_lon = mc2.number_input(t("longitude"), value=float(base[1]), format="%.6f")
        if st.button(t("use_coords")):
            st.session_state["gps_acc"] = None
            apply_position(float(m_lat), float(m_lon))

    info = st.session_state.get("nearest_info")
    if info:
        lat, lon = st.session_state["last_coords"]
        acc = st.session_state.get("gps_acc")
        st.caption(t("your_position").format(lat=lat, lon=lon, acc=acc) if acc else f"{lat:.5f}, {lon:.5f}")
        st.success(t("nearest_found").format(stop=info["stop"], dist=info["dist"]))
        if acc and acc > 300:
            st.warning(t("low_accuracy").format(acc=acc))
        if info["dist"] > FAR_AWAY_KM:
            st.warning(t("geo_far").format(dist=info["dist"]))
        if info["others"]:
            st.caption(
                f"{t('nearest_others')}: "
                + ", ".join(f"{n} ({d:.2f} {t('km')})" for n, d in info["others"])
            )

    # ---- Selection -----------------------------------------------------------
    def swap():
        st.session_state["origin_name"], st.session_state["dest_name"] = (
            st.session_state["dest_name"],
            st.session_state["origin_name"],
        )

    c1, c2, c3 = st.columns([5, 1, 5])
    c1.selectbox(t("current_location"), names, key="origin_name")
    c2.write("")
    c2.write("")
    c2.button(t("swap"), on_click=swap)
    c3.selectbox(t("destination"), names, key="dest_name")

    if st.button(t("plan"), type="primary"):
        o = stops[stops["STOP_NAME"] == st.session_state["origin_name"]].iloc[0]
        d = stops[stops["STOP_NAME"] == st.session_state["dest_name"]].iloc[0]
        if o["STOP_ID"] == d["STOP_ID"]:
            st.session_state.pop("journey", None)
            st.warning(t("same_stop"))
        else:
            km = haversine(o["LATITUDE"], o["LONGITUDE"], d["LATITUDE"], d["LONGITUDE"])
            wait, estimated = get_wait_time(o["STOP_ID"])
            routes = get_direct_routes(o["STOP_ID"], d["STOP_ID"])
            path, route_id, headway = pd.DataFrame(), None, DEFAULT_HEADWAY_SECS
            if not routes.empty:
                best_route = routes.iloc[0]
                route_id = int(best_route["ROUTE_ID"])
                path = get_route_path(route_id, reverse=int(best_route["FROM_SEQ"]) > int(best_route["TO_SEQ"]))
                headway = get_route_headway(route_id)
                if path.empty or o["STOP_ID"] not in path["STOP_ID"].values:
                    path = pd.DataFrame()
            st.session_state["journey"] = {
                "o": o.to_dict(), "d": d.to_dict(), "km": km,
                "fare": calc_fare(km), "travel": calc_journey_time(km),
                "wait": wait, "estimated": estimated,
                "routes": routes, "path": path, "route_id": route_id, "headway": headway,
                "gps": st.session_state.get("last_coords"),
            }

    j = st.session_state.get("journey")
    if not j:
        return

    # ---- Result cards --------------------------------------------------------
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(t("distance"), f"{j['km']:.2f} {t('km')}")
    m2.metric(t("total_time"), f"{j['travel'] + j['wait']} {t('min')}")
    m3.metric(t("wait_time"), f"{j['wait']} {t('min')}")
    m4.metric(t("fare"), f"{j['fare']:,} {t('rwf')}")
    st.caption(t("wait_estimated") if j["estimated"] else t("wait_schedule"))

    # ---- Direct routes -------------------------------------------------------
    st.subheader(t("direct_routes"))
    if j["routes"].empty:
        st.info(t("no_direct"))
    else:
        for _, r in j["routes"].iterrows():
            between = abs(int(r["TO_SEQ"]) - int(r["FROM_SEQ"])) - 1
            st.write(f"🚌 **{r['ROUTE_SHORT_NAME']}** · {r['ROUTE_LONG_NAME']}  ·  {max(between, 0)} {t('stops_between')}")

    # ---- Live bus tracker + map ----------------------------------------------
    render_live_section()


# ----------------------------------------------------------------------------
# 8. TAB: DATABASE SECURITY TEST (admin)
# ----------------------------------------------------------------------------
def render_security():
    st.write(t("sec_intro"))
    st.code(TRIGGER_TEST_SQL, language="sql")

    if st.button(t("run_test")):
        conn = None
        try:
            conn = get_connection()
            with conn.cursor() as cur:
                cur.execute(TRIGGER_TEST_SQL)
            conn.rollback()  # never keep the test row
            st.warning(t("test_not_blocked"))
        except oracledb.DatabaseError as exc:
            st.success(t("test_blocked"))
            st.code(str(exc))
        except Exception as exc:  # noqa: BLE001
            st.error(f"{t('db_error')}: {exc}")
        finally:
            if conn:
                try:
                    conn.rollback()
                    conn.close()
                except Exception:  # noqa: BLE001
                    pass

    st.subheader(t("audit_log"))
    df, err = run_query(f"SELECT * FROM AUDIT_LOG ORDER BY {AUDIT_ORDER_COL} DESC FETCH FIRST 20 ROWS ONLY")
    if err:
        st.error(f"{t('db_error')}: {err}")
    elif df.empty:
        st.info(t("no_audit"))
    else:
        st.dataframe(df)


# ----------------------------------------------------------------------------
# 9. TAB: ADMIN DASHBOARD (admin)
# ----------------------------------------------------------------------------
def count_table(table: str):
    df, err = run_query(f"SELECT COUNT(*) AS N FROM {table}")
    if err or df.empty:
        return None, err
    return int(df.iloc[0, 0]), None


def render_dashboard():
    if st.button(t("refresh")):
        load_stops.clear()
        st.rerun()

    cols = st.columns(4)
    errors = []
    for col, (label, table) in zip(
        cols,
        [(t("agencies"), "AGENCIES"), (t("routes"), "ROUTES"),
         (t("stops"), "BUS_STOPS"), (t("audit_entries"), "AUDIT_LOG")],
    ):
        n, err = count_table(table)
        col.metric(label, "—" if n is None else f"{n:,}")
        if err:
            errors.append(f"{table}: {err}")
    for e in errors:
        st.error(f"{t('db_error')} - {e}")

    st.subheader(t("routes_per_agency"))
    df, err = run_query(
        "SELECT a.AGENCY_NAME, COUNT(r.ROUTE_ID) AS ROUTES "
        "FROM AGENCIES a LEFT JOIN ROUTES r ON r.AGENCY_ID = a.AGENCY_ID "
        "GROUP BY a.AGENCY_NAME ORDER BY ROUTES DESC"
    )
    if err:
        st.error(f"{t('db_error')}: {err}")
    elif df.empty:
        st.info(t("no_data"))
    else:
        st.bar_chart(df.set_index("AGENCY_NAME")["ROUTES"])

    st.subheader(t("coord_check"))
    df, err = run_query(
        "SELECT STOP_ID, STOP_NAME, LATITUDE, LONGITUDE FROM BUS_STOPS "
        "WHERE LATITUDE IS NULL OR LONGITUDE IS NULL "
        "OR LATITUDE NOT BETWEEN -2.2 AND -1.7 OR LONGITUDE NOT BETWEEN 29.9 AND 30.3 ORDER BY STOP_ID"
    )
    if err:
        st.error(f"{t('db_error')}: {err}")
    elif df.empty:
        st.success(t("coord_ok"))
    else:
        st.warning(t("coord_bad"))
        st.dataframe(df)

    st.subheader(t("recent_audit"))
    df, err = run_query(f"SELECT * FROM AUDIT_LOG ORDER BY {AUDIT_ORDER_COL} DESC FETCH FIRST 10 ROWS ONLY")
    if err:
        st.error(f"{t('db_error')}: {err}")
    elif df.empty:
        st.info(t("no_audit"))
    else:
        st.dataframe(df)


# ----------------------------------------------------------------------------
# 10. MAIN LAYOUT
# ----------------------------------------------------------------------------
if is_admin:
    tab1, tab2, tab3 = st.tabs([t("tab_planner"), t("tab_security"), t("tab_dashboard")])
    with tab1:
        render_planner()
    with tab2:
        render_security()
    with tab3:
        render_dashboard()
else:
    render_planner()
