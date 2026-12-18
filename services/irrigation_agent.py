"""
Intelligent Irrigation Scheduling Agent.

Combines:
1. Input validation
2. Trained Random Forest ML prediction
3. Agronomic safety & decision rules
4. Documented water-quantity estimation (crop water need, growth stage,
   soil retention, effective rainfall, and field area)
5. Explainable recommendation generation

NOTE: All recommendations are advisory and should be reviewed alongside
local field conditions.
"""

from datetime import date, timedelta
from ai.predictor import IrrigationPredictor

STAGE_COEFFICIENTS = {
    "Initial": 0.70,
    "Vegetative": 1.00,
    "Flowering": 1.20,
    "Maturity": 0.75,
}

SOIL_RETENTION_FACTORS = {
    "Sandy": 1.15,   # Drains quickly; needs slightly more frequent/higher volume
    "Loamy": 1.00,   # Balanced retention
    "Clay": 0.85,    # High retention; lower volume per event to avoid waterlogging
    "Silty": 0.95,
    "Peaty": 0.90,
}


class IrrigationAgent:
    """Explainable AI decision-making agent for irrigation scheduling."""

    def __init__(self, predictor: IrrigationPredictor | None = None):
        self.predictor = predictor or IrrigationPredictor()

    def validate_inputs(self, data: dict) -> list[str]:
        """Validate required agricultural inputs and return a list of issues."""
        errors = []
        required = [
            "soil_moisture",
            "temperature_c",
            "humidity_percent",
            "rainfall_mm",
            "crop_type",
            "growth_stage",
            "soil_type",
        ]
        for key in required:
            if data.get(key) is None or data.get(key) == "":
                errors.append(f"Missing required input: {key}")

        if errors:
            return errors

        if not (0 <= float(data["soil_moisture"]) <= 100):
            errors.append("Soil moisture must be between 0% and 100%.")
        if not (-10 <= float(data["temperature_c"]) <= 55):
            errors.append("Temperature must be between -10°C and 55°C.")
        if not (0 <= float(data["humidity_percent"]) <= 100):
            errors.append("Humidity must be between 0% and 100%.")
        if float(data["rainfall_mm"]) < 0:
            errors.append("Rainfall cannot be negative.")
        return errors

    def estimate_water_liters(
        self,
        field_size_hectares: float,
        crop_water_mm_per_day: float,
        growth_stage: str,
        soil_type: str,
        rainfall_mm: float,
    ) -> float:
        """
        Documented agronomic water estimation:
        1 mm of water over 1 hectare = 10,000 liters.
        Net mm = max(0, (crop_water_mm_per_day * stage_coeff * soil_factor) - (0.7 * rainfall_mm))
        """
        stage_coeff = STAGE_COEFFICIENTS.get(growth_stage, 1.0)
        soil_factor = SOIL_RETENTION_FACTORS.get(soil_type, 1.0)
        effective_rain = 0.7 * max(0.0, rainfall_mm)
        net_mm = max(0.0, (crop_water_mm_per_day * stage_coeff * soil_factor) - effective_rain)
        liters = net_mm * 10000.0 * max(0.01, field_size_hectares)
        return round(liters, 1)

    def evaluate(
        self,
        data: dict,
        field_size_hectares: float = 1.0,
        optimal_moisture_min: float = 40.0,
        optimal_moisture_max: float = 70.0,
        crop_water_mm_per_day: float = 5.0,
        forecast_summary: str = "Clear",
    ) -> dict:
        """Analyze field conditions and return an explainable irrigation decision."""
        validation_errors = self.validate_inputs(data)
        if validation_errors:
            return {
                "ml_prediction": "More Information Required",
                "ml_confidence": 0.0,
                "agent_decision": "More Information Required",
                "recommended_date": None,
                "time_window": "N/A",
                "estimated_water_liters": 0.0,
                "explanation": "Cannot generate recommendation: " + "; ".join(validation_errors),
            }

        soil_moisture = float(data["soil_moisture"])
        temperature_c = float(data["temperature_c"])
        humidity_percent = float(data["humidity_percent"])
        rainfall_mm = float(data["rainfall_mm"])
        crop_type = str(data["crop_type"])
        growth_stage = str(data["growth_stage"])
        soil_type = str(data["soil_type"])

        ml_label, ml_conf = self.predictor.predict(
            {
                "soil_moisture": soil_moisture,
                "temperature_c": temperature_c,
                "humidity_percent": humidity_percent,
                "rainfall_mm": rainfall_mm,
                "crop_type": crop_type,
                "growth_stage": growth_stage,
                "soil_type": soil_type,
            }
        )

        reasons = [
            f"AI Model (Random Forest) predicted '{ml_label}' with {ml_conf * 100:.1f}% confidence."
        ]

        # Safety & agronomic rules
        today = date.today()
        if soil_moisture >= optimal_moisture_max:
            decision = "No Irrigation Needed"
            rec_date = None
            time_window = "N/A"
            water_liters = 0.0
            reasons.append(
                f"Soil moisture ({soil_moisture:.1f}%) is at or above the optimal upper threshold "
                f"({optimal_moisture_max:.1f}%) for {crop_type}. Irrigating now risks waterlogging."
            )
        elif rainfall_mm >= 15.0 or forecast_summary == "Heavy Rain":
            decision = "Delay Irrigation"
            rec_date = today + timedelta(days=2)
            time_window = "06:00 - 08:00"
            water_liters = 0.0
            reasons.append(
                f"Significant rainfall ({rainfall_mm:.1f} mm) or heavy rain forecast ({forecast_summary}) "
                "is expected to replenish soil moisture naturally."
            )
        elif soil_moisture < optimal_moisture_min or ml_label == "Irrigation Required":
            if forecast_summary == "Light Rain" and soil_moisture >= (optimal_moisture_min - 5.0):
                decision = "Delay Irrigation"
                rec_date = today + timedelta(days=1)
                time_window = "06:00 - 08:00"
                water_liters = self.estimate_water_liters(
                    field_size_hectares, crop_water_mm_per_day, growth_stage, soil_type, rainfall_mm
                )
                reasons.append(
                    f"Soil moisture ({soil_moisture:.1f}%) is slightly below optimal ({optimal_moisture_min:.1f}%), "
                    "but light rain is forecast; delaying 24 hours avoids unnecessary water use."
                )
            else:
                decision = "Irrigate Now"
                rec_date = today
                time_window = "06:00 - 08:00" if temperature_c >= 25.0 else "17:30 - 19:30"
                water_liters = self.estimate_water_liters(
                    field_size_hectares, crop_water_mm_per_day, growth_stage, soil_type, rainfall_mm
                )
                reasons.append(
                    f"Soil moisture ({soil_moisture:.1f}%) is below the optimal range "
                    f"({optimal_moisture_min:.1f}%–{optimal_moisture_max:.1f}%) for {crop_type} "
                    f"in the {growth_stage} stage on {soil_type} soil."
                )
                reasons.append(
                    f"Estimated water volume ({water_liters:,.0f} L) is calculated from crop water need "
                    f"({crop_water_mm_per_day} mm/day), {growth_stage} stage factor, {soil_type} soil factor, "
                    f"and {field_size_hectares} ha field size."
                )
        else:
            decision = "No Irrigation Needed"
            rec_date = None
            time_window = "N/A"
            water_liters = 0.0
            reasons.append(
                f"Soil moisture ({soil_moisture:.1f}%) is within the healthy range "
                f"({optimal_moisture_min:.1f}%–{optimal_moisture_max:.1f}%) for {crop_type}."
            )

        reasons.append("Advisory notice: Verify field conditions before operating irrigation equipment.")

        return {
            "ml_prediction": ml_label,
            "ml_confidence": ml_conf,
            "agent_decision": decision,
            "recommended_date": rec_date,
            "time_window": time_window,
            "estimated_water_liters": water_liters,
            "explanation": " ".join(reasons),
        }
