"""Clima y olas inventados con la forma de las respuestas de Open-Meteo.

Sirven para las pruebas y para ver la web sin internet. Las mareas son reales:
salen de la tabla de octubre de 2026 guardada en tests/fixtures.
"""
import datetime as dt
import json
import math
from pathlib import Path

FIX = Path(__file__).parent / "fixtures"
INICIO = dt.date(2026, 10, 9)

# (rumbo en grados, km/h base) para cada día
PLAN = [(180, 22), (225, 16), (0, 20), (45, 26), (135, 32), (270, 9), (180, 14), (200, 12), (200, 12)]


def clima(dias=9):
    t, vel, dirs, raf, lluvia, prob, temp, is_day = [], [], [], [], [], [], [], []
    for d in range(dias):
        fecha = INICIO + dt.timedelta(days=d)
        grados, base = PLAN[d % len(PLAN)]
        for h in range(24):
            t.append(f"{fecha.isoformat()}T{h:02d}:00")
            brisa = 6 if 14 <= h <= 18 else 0
            v = base + brisa + 3 * math.sin(h / 24 * 2 * math.pi)
            vel.append(round(v, 1))
            dirs.append((grados + 10 * math.sin(h)) % 360)
            raf.append(round(v * 1.5, 1))
            llueve = d == 2 and 15 <= h <= 18
            lluvia.append(5.0 if llueve else 0.0)
            prob.append(80 if llueve else 10)
            temp.append(round(14 + 5 * math.sin((h - 9) / 24 * 2 * math.pi), 1))
            is_day.append(1 if 7 <= h <= 19 else 0)
    daily_t = [(INICIO + dt.timedelta(days=d)).isoformat() for d in range(dias)]
    return {
        "hourly": {
            "time": t, "wind_speed_10m": vel, "wind_direction_10m": dirs, "wind_gusts_10m": raf,
            "rain": lluvia, "precipitation": lluvia, "precipitation_probability": prob,
            "temperature_2m": temp, "is_day": is_day,
        },
        "daily": {
            "time": daily_t,
            "sunrise": [f"{x}T06:41" for x in daily_t],
            "sunset": [f"{x}T19:33" for x in daily_t],
        },
        "_obtenido": f"{INICIO.isoformat()}T11:07",
    }


def olas(dias=9):
    t, alto, dirs, per, sst = [], [], [], [], []
    for d in range(dias):
        fecha = INICIO + dt.timedelta(days=d)
        for h in range(24):
            t.append(f"{fecha.isoformat()}T{h:02d}:00")
            alto.append(1.8 if d == 4 else round(0.9 + 0.2 * math.sin(h / 6), 2))
            dirs.append(120)
            per.append(8)
            sst.append(13.5)
    return {"hourly": {"time": t, "wave_height": alto, "wave_direction": dirs,
                       "wave_period": per, "sea_surface_temperature": sst},
            "_obtenido": f"{INICIO.isoformat()}T11:07"}


def mareas_dias():
    return json.loads((FIX / "mareas-2026-10.json").read_text())["dias"]
