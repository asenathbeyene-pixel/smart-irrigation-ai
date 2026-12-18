"""
Live weather integration using the free Open-Meteo API (no API key required).
Defaults to Debre Tabor, Ethiopia (11.85° N, 38.01° E).
"""

import json
import urllib.request
from datetime import date


DEBRE_TABOR_LAT = 11.85
DEBRE_TABOR_LON = 38.01


def _map_forecast(precip_mm: float, weather_code: int) -> str:
    if precip_mm >= 10.0 or weather_code in (65, 82, 95, 96, 99):
        return "Heavy Rain"
    if precip_mm > 0.0 or weather_code in (51, 53, 55, 61, 63, 80, 81):
        return "Light Rain"
    if weather_code in (2, 3, 45, 48):
        return "Cloudy"
    return "Clear"


def fetch_live_weather(
    latitude: float = DEBRE_TABOR_LAT,
    longitude: float = DEBRE_TABOR_LON,
    timeout: int = 8,
) -> dict:
    """Fetch current temperature, humidity, and precipitation from Open-Meteo."""
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        "&current=temperature_2m,relative_humidity_2m,precipitation,weather_code"
        "&timezone=Africa%2FAddis_Ababa"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "SmartIrrigationAI/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    current = payload.get("current", {})
    temp_c = float(current["temperature_2m"])
    humidity = float(current["relative_humidity_2m"])
    precip = float(current.get("precipitation", 0.0))
    w_code = int(current.get("weather_code", 0))

    return {
        "temperature_c": round(temp_c, 1),
        "humidity_percent": round(humidity, 1),
        "rainfall_mm": round(precip, 1),
        "forecast_summary": _map_forecast(precip, w_code),
        "observation_date": date.today(),
    }
