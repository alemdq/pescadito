"""Configuración general: zona horaria, fuentes, franjas y parámetros del puntaje.

Los números del puntaje salen de notas de pesca de Mar del Plata y son una base:
se van a ajustar con lo que la gente cuente en "¿cómo te fue?".
"""
from zoneinfo import ZoneInfo

TZ_NAME = "America/Argentina/Buenos_Aires"
TZ = ZoneInfo(TZ_NAME)

# Punto donde se pide el clima y las olas: frente al puerto.
# El viento es el mismo para toda la costa; lo que cambia por spot es el reparo.
LAT = -38.039
LON = -57.526

# Días que muestra la web (hoy + 6)
DIAS = 7

# Franjas de 3 horas: 0–3, 3–6, … 21–24
FRANJAS = [0, 3, 6, 9, 12, 15, 18, 21]
FRANJA_HORAS = 3

# ─── Pesos del puntaje (suman 1) ───
PESO_MAREA = 0.30
PESO_VIENTO = 0.25
PESO_AGUA = 0.15
PESO_HORA = 0.15
PESO_TEMPORADA = 0.15

# Viento que llega al spot: con esto el factor de viento vale 0
VIENTO_FACTOR_CERO = 25  # km/h

# ─── Cortes: si pasa alguno, el puntaje es 0 ("quedate en casa") ───
# Los de lluvia y olas son los mismos que usa el bot de Telegram.
CORTE_LLUVIA_MM = 3        # más de 3 mm en alguna hora de la franja
CORTE_PROB_LLUVIA = 70     # 70 % o más de probabilidad
CORTE_OLA_M = 1.6          # 1,6 m o más
CORTE_VIENTO_SPOT = 20     # más de 20 km/h llegando al spot

# Claridad del agua según de dónde sopla (sur = agua más clara)
AGUA_POR_RUMBO = {"N": 0.55, "NE": 0.4, "E": 0.35, "SE": 0.5, "S": 0.9, "SO": 0.85, "O": 0.75, "NO": 0.65}

# Temporada por mes (corvina fuerte en nov–dic, pejerrey en dic–ene y en invierno)
TEMPORADA_POR_MES = {1: 0.85, 2: 0.75, 3: 0.7, 4: 0.65, 5: 0.65, 6: 0.7,
                     7: 0.75, 8: 0.7, 9: 0.7, 10: 0.8, 11: 0.95, 12: 0.95}

# Categorías por puntaje redondeado
CATEGORIAS = [  # (desde, clave, texto)
    (8, "pinta", "pinta bien"),
    (6, "zafa", "zafa"),
    (4, "flojo", "flojo"),
    (0, "casa", "quedate en casa"),
]

# Fuentes
OPEN_METEO_CLIMA = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_MAR = "https://marine-api.open-meteo.com/v1/marine"
MAREAS_URL = "https://tablademareas.com/ar/buenos-aires/mar-del-plata"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
