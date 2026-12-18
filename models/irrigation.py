from database import db
from models.user import utc_now


class IrrigationSchedule(db.Model):
    """Recommended or planned irrigation schedule for a field."""

    __tablename__ = "irrigation_schedules"

    id = db.Column(db.Integer, primary_key=True)
    field_id = db.Column(
        db.Integer, db.ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recommended_date = db.Column(db.Date, nullable=False)
    time_window = db.Column(db.String(60), nullable=False, default="06:00 - 08:00")
    estimated_water_liters = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(
        db.String(30), nullable=False, default="Scheduled"
    )  # Scheduled, Completed, Cancelled, Delayed
    reason = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"<IrrigationSchedule field={self.field_id} {self.recommended_date} ({self.status})>"


class IrrigationHistory(db.Model):
    """Completed irrigation event record."""

    __tablename__ = "irrigation_history"

    id = db.Column(db.Integer, primary_key=True)
    field_id = db.Column(
        db.Integer, db.ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True
    )
    schedule_id = db.Column(
        db.Integer, db.ForeignKey("irrigation_schedules.id", ondelete="SET NULL"), nullable=True
    )
    irrigation_date = db.Column(db.Date, nullable=False)
    water_used_liters = db.Column(db.Float, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False, default=45)
    method = db.Column(db.String(40), nullable=False, default="Drip")
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"<IrrigationHistory field={self.field_id} {self.water_used_liters}L>"


class AIPrediction(db.Model):
    """Stored AI model prediction and intelligent agent decision."""

    __tablename__ = "ai_predictions"

    id = db.Column(db.Integer, primary_key=True)
    field_id = db.Column(
        db.Integer, db.ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True
    )
    soil_moisture = db.Column(db.Float, nullable=False)
    temperature_c = db.Column(db.Float, nullable=False)
    humidity_percent = db.Column(db.Float, nullable=False)
    rainfall_mm = db.Column(db.Float, nullable=False)
    crop_type = db.Column(db.String(80), nullable=False)
    growth_stage = db.Column(db.String(40), nullable=False)
    soil_type = db.Column(db.String(40), nullable=False)

    ml_prediction = db.Column(
        db.String(40), nullable=False
    )  # Irrigation Required / Irrigation Not Required
    ml_confidence = db.Column(db.Float, nullable=False)
    agent_decision = db.Column(
        db.String(40), nullable=False
    )  # Irrigate Now / Delay Irrigation / No Irrigation Needed / More Information Required
    estimated_water_liters = db.Column(db.Float, nullable=False, default=0.0)
    explanation = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"<AIPrediction field={self.field_id} decision={self.agent_decision}>"


class SimulatedSensorReading(db.Model):
    """Software-simulated sensor readings (never mixed with real farm measurements)."""

    __tablename__ = "simulated_sensor_readings"

    id = db.Column(db.Integer, primary_key=True)
    field_id = db.Column(
        db.Integer, db.ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True
    )
    soil_moisture_percent = db.Column(db.Float, nullable=False)
    soil_temperature_c = db.Column(db.Float, nullable=False)
    air_temperature_c = db.Column(db.Float, nullable=False)
    air_humidity_percent = db.Column(db.Float, nullable=False)
    label = db.Column(
        db.String(120),
        nullable=False,
        default="SIMULATED DATA — NO PHYSICAL SENSOR CONNECTED",
    )
    recorded_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    field = db.relationship("Field", backref="simulated_readings")

    def __repr__(self) -> str:
        return f"<SimulatedSensorReading field={self.field_id} moisture={self.soil_moisture_percent}%>"
