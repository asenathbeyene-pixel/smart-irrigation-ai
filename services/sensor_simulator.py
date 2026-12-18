"""
Software-only virtual sensor simulator.

Generates realistic-looking demonstration readings for:
- Soil moisture (%)
- Soil temperature (°C)
- Air temperature (°C)
- Air humidity (%)

All readings are strictly labeled as simulated data.
"""

import random


def generate_simulated_reading(previous_moisture: float | None = None) -> dict:
    """Generate a single realistic-looking simulated sensor reading."""
    if previous_moisture is not None:
        delta = random.uniform(-2.5, 2.5)
        soil_moisture = round(max(15.0, min(85.0, previous_moisture + delta)), 1)
    else:
        soil_moisture = round(random.uniform(25.0, 65.0), 1)

    air_temp = round(random.uniform(16.0, 29.0), 1)
    soil_temp = round(max(10.0, air_temp - random.uniform(1.5, 4.5)), 1)
    air_humidity = round(random.uniform(35.0, 82.0), 1)

    return {
        "soil_moisture_percent": soil_moisture,
        "soil_temperature_c": soil_temp,
        "air_temperature_c": air_temp,
        "air_humidity_percent": air_humidity,
    }
