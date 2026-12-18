from functools import wraps
from flask import Blueprint, current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from database import db
from models import (
    AIPrediction,
    Field,
    IrrigationSchedule,
    SimulatedSensorReading,
    SoilReading,
    User,
)
from services.irrigation_agent import IrrigationAgent
from services.sensor_simulator import generate_simulated_reading

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _get_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="android-api-auth")


def api_farmer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401
        token = auth_header.split(" ", 1)[1].strip()
        try:
            data = _get_serializer().loads(token, max_age=28800)
        except (BadSignature, SignatureExpired):
            return jsonify({"error": "Invalid or expired token"}), 401

        user = db.session.get(User, data.get("user_id"))
        if not user or not user.is_active or user.is_admin or not user.farmer_profile:
            return jsonify({"error": "Farmer access required"}), 403
        g.api_user = user
        return f(*args, **kwargs)

    return decorated


def _get_owned_field_or_error(field_id: int):
    field = db.session.get(Field, field_id)
    if not field:
        return None, (jsonify({"error": "Field not found"}), 404)
    if field.farmer_id != g.api_user.farmer_profile.id:
        return None, (jsonify({"error": "Forbidden"}), 403)
    return field, None


@api_bp.route("/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid username or password"}), 401
    if not user.is_active:
        return jsonify({"error": "Account is deactivated"}), 403

    token = _get_serializer().dumps({"user_id": user.id, "role": user.role})
    return jsonify(
        {
            "token": token,
            "user": {
                "id": user.id,
                "username": user.username,
                "role": user.role,
                "full_name": user.farmer_profile.full_name if user.farmer_profile else user.username,
            },
        }
    )


@api_bp.route("/fields", methods=["GET"])
@api_farmer_required
def api_fields():
    fields = Field.query.filter_by(farmer_id=g.api_user.farmer_profile.id).all()
    return jsonify(
        {
            "fields": [
                {
                    "id": f.id,
                    "name": f.name,
                    "location": f.location,
                    "size_hectares": f.size_hectares,
                    "soil_type": f.soil_type,
                    "crop": f.crop.name if f.crop else "N/A",
                    "growth_stage": f.growth_stage,
                }
                for f in fields
            ]
        }
    )


@api_bp.route("/soil", methods=["POST"])
@api_farmer_required
def api_add_soil():
    data = request.get_json(silent=True) or {}
    field_id = data.get("field_id")
    moisture = data.get("moisture_percent")
    if field_id is None or moisture is None:
        return jsonify({"error": "field_id and moisture_percent are required"}), 400
    _, err = _get_owned_field_or_error(int(field_id))
    if err:
        return err

    reading = SoilReading(
        field_id=int(field_id),
        moisture_percent=float(moisture),
        soil_temperature_c=data.get("soil_temperature_c"),
        ph_level=data.get("ph_level"),
        notes=data.get("notes"),
    )
    db.session.add(reading)
    db.session.commit()
    return jsonify({"id": reading.id, "moisture_percent": reading.moisture_percent}), 201


@api_bp.route("/sensors/generate", methods=["POST"])
@api_farmer_required
def api_generate_sensor():
    data = request.get_json(silent=True) or {}
    field_id = data.get("field_id")
    if not field_id:
        return jsonify({"error": "field_id is required"}), 400
    _, err = _get_owned_field_or_error(int(field_id))
    if err:
        return err

    last = (
        SimulatedSensorReading.query.filter_by(field_id=int(field_id))
        .order_by(SimulatedSensorReading.recorded_at.desc())
        .first()
    )
    sim = generate_simulated_reading(last.soil_moisture_percent if last else None)
    rec = SimulatedSensorReading(
        field_id=int(field_id),
        soil_moisture_percent=sim["soil_moisture_percent"],
        soil_temperature_c=sim["soil_temperature_c"],
        air_temperature_c=sim["air_temperature_c"],
        air_humidity_percent=sim["air_humidity_percent"],
        label="SIMULATED DATA — NO PHYSICAL SENSOR CONNECTED",
    )
    db.session.add(rec)
    db.session.commit()
    return jsonify(
        {
            "id": rec.id,
            "field_id": rec.field_id,
            "soil_moisture_percent": rec.soil_moisture_percent,
            "soil_temperature_c": rec.soil_temperature_c,
            "air_temperature_c": rec.air_temperature_c,
            "air_humidity_percent": rec.air_humidity_percent,
            "label": rec.label,
            "recorded_at": rec.recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
        }
    )


@api_bp.route("/ai-predict", methods=["POST"])
@api_farmer_required
def api_ai_predict():
    data = request.get_json(silent=True) or {}
    field_id = data.get("field_id")
    if not field_id:
        return jsonify({"error": "field_id is required"}), 400
    field, err = _get_owned_field_or_error(int(field_id))
    if err:
        return err

    crop = field.crop
    crop_name = crop.name if crop else "Maize"
    agent = IrrigationAgent()
    result = agent.evaluate(
        data={
            "soil_moisture": data.get("soil_moisture"),
            "temperature_c": data.get("temperature_c"),
            "humidity_percent": data.get("humidity_percent"),
            "rainfall_mm": data.get("rainfall_mm", 0.0),
            "crop_type": crop_name,
            "growth_stage": field.growth_stage,
            "soil_type": field.soil_type,
        },
        field_size_hectares=field.size_hectares,
        optimal_moisture_min=crop.optimal_moisture_min if crop else 40.0,
        optimal_moisture_max=crop.optimal_moisture_max if crop else 70.0,
        crop_water_mm_per_day=crop.water_need_mm_per_day if crop else 5.0,
        forecast_summary=data.get("forecast_summary", "Clear"),
    )

    pred = AIPrediction(
        field_id=field.id,
        soil_moisture=float(data.get("soil_moisture", 0.0)),
        temperature_c=float(data.get("temperature_c", 0.0)),
        humidity_percent=float(data.get("humidity_percent", 0.0)),
        rainfall_mm=float(data.get("rainfall_mm", 0.0)),
        crop_type=crop_name,
        growth_stage=field.growth_stage,
        soil_type=field.soil_type,
        ml_prediction=result["ml_prediction"],
        ml_confidence=result["ml_confidence"],
        agent_decision=result["agent_decision"],
        estimated_water_liters=result["estimated_water_liters"],
        explanation=result["explanation"],
    )
    db.session.add(pred)
    if result["recommended_date"] is not None:
        db.session.add(
            IrrigationSchedule(
                field_id=field.id,
                recommended_date=result["recommended_date"],
                time_window=result["time_window"],
                estimated_water_liters=result["estimated_water_liters"],
                status="Scheduled" if result["agent_decision"] == "Irrigate Now" else "Delayed",
                reason=result["explanation"],
            )
        )
    db.session.commit()

    return jsonify(
        {
            "agent_decision": result["agent_decision"],
            "ml_prediction": result["ml_prediction"],
            "ml_confidence": result["ml_confidence"],
            "estimated_water_liters": result["estimated_water_liters"],
            "explanation": result["explanation"],
        }
    )


@api_bp.route("/schedules", methods=["GET"])
@api_farmer_required
def api_schedules():
    field_ids = [f.id for f in Field.query.filter_by(farmer_id=g.api_user.farmer_profile.id).all()]
    items = (
        IrrigationSchedule.query.filter(IrrigationSchedule.field_id.in_(field_ids))
        .order_by(IrrigationSchedule.recommended_date.desc())
        .all()
        if field_ids
        else []
    )
    return jsonify(
        {
            "schedules": [
                {
                    "id": s.id,
                    "field_name": s.field.name,
                    "recommended_date": str(s.recommended_date),
                    "time_window": s.time_window,
                    "estimated_water_liters": s.estimated_water_liters,
                    "status": s.status,
                    "reason": s.reason,
                }
                for s in items
            ]
        }
    )
