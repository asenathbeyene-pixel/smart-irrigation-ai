from database import db
from models.user import utc_now


class Crop(db.Model):
    """Crop catalog with agronomic reference parameters for irrigation estimation."""

    __tablename__ = "crops"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    optimal_moisture_min = db.Column(db.Float, nullable=False, default=40.0)
    optimal_moisture_max = db.Column(db.Float, nullable=False, default=70.0)
    water_need_mm_per_day = db.Column(db.Float, nullable=False, default=5.0)
    growth_duration_days = db.Column(db.Integer, nullable=False, default=110)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    fields = db.relationship("Field", backref="crop", lazy=True)

    def __repr__(self) -> str:
        return f"<Crop {self.name}>"


class Field(db.Model):
    """Agricultural field owned by a farmer."""

    __tablename__ = "fields"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(
        db.Integer, db.ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    crop_id = db.Column(
        db.Integer, db.ForeignKey("crops.id", ondelete="SET NULL"), nullable=True
    )
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    size_hectares = db.Column(db.Float, nullable=False)
    soil_type = db.Column(db.String(40), nullable=False)  # Sandy, Loamy, Clay, Silty, Peaty
    growth_stage = db.Column(
        db.String(40), nullable=False, default="Vegetative"
    )  # Initial, Vegetative, Flowering, Maturity
    planting_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    soil_readings = db.relationship(
        "SoilReading", backref="field", lazy=True, cascade="all, delete-orphan"
    )
    weather_records = db.relationship(
        "WeatherRecord", backref="field", lazy=True, cascade="all, delete-orphan"
    )
    irrigation_schedules = db.relationship(
        "IrrigationSchedule", backref="field", lazy=True, cascade="all, delete-orphan"
    )
    irrigation_history = db.relationship(
        "IrrigationHistory", backref="field", lazy=True, cascade="all, delete-orphan"
    )
    ai_predictions = db.relationship(
        "AIPrediction", backref="field", lazy=True, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Field {self.name} ({self.soil_type})>"


class SoilReading(db.Model):
    """Manual soil moisture observation for a field."""

    __tablename__ = "soil_readings"

    id = db.Column(db.Integer, primary_key=True)
    field_id = db.Column(
        db.Integer, db.ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True
    )
    moisture_percent = db.Column(db.Float, nullable=False)
    soil_temperature_c = db.Column(db.Float, nullable=True)
    ph_level = db.Column(db.Float, nullable=True)
    notes = db.Column(db.String(255), nullable=True)
    recorded_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"<SoilReading field={self.field_id} moisture={self.moisture_percent}%>"


class WeatherRecord(db.Model):
    """Manual weather observation and forecast for a field."""

    __tablename__ = "weather_records"

    id = db.Column(db.Integer, primary_key=True)
    field_id = db.Column(
        db.Integer, db.ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True
    )
    temperature_c = db.Column(db.Float, nullable=False)
    humidity_percent = db.Column(db.Float, nullable=False)
    rainfall_mm = db.Column(db.Float, nullable=False, default=0.0)
    forecast_summary = db.Column(
        db.String(40), nullable=False, default="Clear"
    )  # Clear, Cloudy, Light Rain, Heavy Rain
    observation_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)

    def __repr__(self) -> str:
        return f"<WeatherRecord field={self.field_id} temp={self.temperature_c}C>"
