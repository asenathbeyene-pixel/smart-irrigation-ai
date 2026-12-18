from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, jsonify
from flask_login import current_user

from database import db
from models import (
    Crop,
    Field,
    SoilReading,
    WeatherRecord,
    IrrigationSchedule,
    IrrigationHistory,
    AIPrediction,
    SimulatedSensorReading,
)
from routes.auth import farmer_required
from services.forms import (
    FieldForm,
    SoilReadingForm,
    WeatherRecordForm,
    AIPredictionForm,
)
from services.irrigation_agent import IrrigationAgent
from services.sensor_simulator import generate_simulated_reading
from services.weather_service import fetch_live_weather

farmer_bp = Blueprint("farmer", __name__, url_prefix="/farmer")


def _get_owned_field_or_404(field_id: int) -> Field:
    field = db.get_or_404(Field, field_id)
    if field.farmer_id != current_user.farmer_profile.id:
        abort(403)
    return field


@farmer_bp.route("/dashboard")
@farmer_required
def dashboard():
    farmer = current_user.farmer_profile
    fields = Field.query.filter_by(farmer_id=farmer.id).all()
    field_ids = [f.id for f in fields]

    latest_soil = (
        SoilReading.query.filter(SoilReading.field_id.in_(field_ids))
        .order_by(SoilReading.recorded_at.desc())
        .first()
        if field_ids
        else None
    )
    latest_weather = (
        WeatherRecord.query.filter(WeatherRecord.field_id.in_(field_ids))
        .order_by(WeatherRecord.observation_date.desc())
        .first()
        if field_ids
        else None
    )
    latest_prediction = (
        AIPrediction.query.filter(AIPrediction.field_id.in_(field_ids))
        .order_by(AIPrediction.created_at.desc())
        .first()
        if field_ids
        else None
    )
    upcoming_schedules = (
        IrrigationSchedule.query.filter(
            IrrigationSchedule.field_id.in_(field_ids),
            IrrigationSchedule.status == "Scheduled",
        )
        .order_by(IrrigationSchedule.recommended_date.asc())
        .limit(5)
        .all()
        if field_ids
        else []
    )
    recent_history = (
        IrrigationHistory.query.filter(IrrigationHistory.field_id.in_(field_ids))
        .order_by(IrrigationHistory.irrigation_date.desc())
        .limit(6)
        .all()
        if field_ids
        else []
    )

    water_labels = [str(h.irrigation_date) for h in reversed(recent_history)]
    water_values = [h.water_used_liters for h in reversed(recent_history)]

    soil_history = (
        SoilReading.query.filter(SoilReading.field_id.in_(field_ids))
        .order_by(SoilReading.recorded_at.desc())
        .limit(10)
        .all()
        if field_ids
        else []
    )
    moisture_labels = [s.recorded_at.strftime("%m-%d %H:%M") for s in reversed(soil_history)]
    moisture_values = [s.moisture_percent for s in reversed(soil_history)]

    registered_crops = len({f.crop_id for f in fields if f.crop_id})

    return render_template(
        "farmer/dashboard.html",
        farmer=farmer,
        fields=fields,
        registered_crops=registered_crops,
        latest_soil=latest_soil,
        latest_weather=latest_weather,
        latest_prediction=latest_prediction,
        upcoming_schedules=upcoming_schedules,
        recent_history=recent_history,
        water_labels=water_labels,
        water_values=water_values,
        moisture_labels=moisture_labels,
        moisture_values=moisture_values,
    )


@farmer_bp.route("/fields", methods=["GET", "POST"])
@farmer_required
def fields():
    farmer = current_user.farmer_profile
    form = FieldForm()
    crops = Crop.query.order_by(Crop.name).all()
    form.crop_id.choices = [(c.id, c.name) for c in crops]

    if form.validate_on_submit():
        field = Field(
            farmer_id=farmer.id,
            crop_id=form.crop_id.data,
            name=form.name.data.strip(),
            location=form.location.data.strip(),
            size_hectares=form.size_hectares.data,
            soil_type=form.soil_type.data,
            growth_stage=form.growth_stage.data,
            planting_date=form.planting_date.data,
        )
        db.session.add(field)
        db.session.commit()
        flash("Agricultural field added successfully.", "success")
        return redirect(url_for("farmer.fields"))

    my_fields = Field.query.filter_by(farmer_id=farmer.id).order_by(Field.created_at.desc()).all()
    return render_template("farmer/fields.html", form=form, fields=my_fields)


@farmer_bp.route("/fields/<int:field_id>/edit", methods=["GET", "POST"])
@farmer_required
def edit_field(field_id: int):
    field = _get_owned_field_or_404(field_id)
    form = FieldForm(obj=field)
    crops = Crop.query.order_by(Crop.name).all()
    form.crop_id.choices = [(c.id, c.name) for c in crops]

    if form.validate_on_submit():
        field.name = form.name.data.strip()
        field.location = form.location.data.strip()
        field.size_hectares = form.size_hectares.data
        field.soil_type = form.soil_type.data
        field.crop_id = form.crop_id.data
        field.growth_stage = form.growth_stage.data
        field.planting_date = form.planting_date.data
        db.session.commit()
        flash("Field updated successfully.", "success")
        return redirect(url_for("farmer.fields"))

    return render_template("farmer/edit_field.html", form=form, field=field)


@farmer_bp.route("/fields/<int:field_id>/delete", methods=["POST"])
@farmer_required
def delete_field(field_id: int):
    field = _get_owned_field_or_404(field_id)
    db.session.delete(field)
    db.session.commit()
    flash("Field deleted.", "info")
    return redirect(url_for("farmer.fields"))


@farmer_bp.route("/soil", methods=["GET", "POST"])
@farmer_required
def soil_readings():
    farmer = current_user.farmer_profile
    my_fields = Field.query.filter_by(farmer_id=farmer.id).all()
    form = SoilReadingForm()
    form.field_id.choices = [(f.id, f.name) for f in my_fields]

    if form.validate_on_submit():
        _get_owned_field_or_404(form.field_id.data)
        reading = SoilReading(
            field_id=form.field_id.data,
            moisture_percent=form.moisture_percent.data,
            soil_temperature_c=form.soil_temperature_c.data,
            ph_level=form.ph_level.data,
            notes=(form.notes.data or "").strip() or None,
        )
        db.session.add(reading)
        db.session.commit()
        flash("Soil moisture reading recorded.", "success")
        return redirect(url_for("farmer.soil_readings"))
    elif request.method == "POST":
        flash("Please correct the errors in the soil reading form.", "danger")

    field_ids = [f.id for f in my_fields]
    readings = (
        SoilReading.query.filter(SoilReading.field_id.in_(field_ids))
        .order_by(SoilReading.recorded_at.desc())
        .all()
        if field_ids
        else []
    )
    chart_labels = [r.recorded_at.strftime("%Y-%m-%d %H:%M") for r in reversed(readings[:15])]
    chart_values = [r.moisture_percent for r in reversed(readings[:15])]

    return render_template(
        "farmer/soil.html",
        form=form,
        readings=readings,
        has_fields=bool(my_fields),
        chart_labels=chart_labels,
        chart_values=chart_values,
    )


@farmer_bp.route("/weather", methods=["GET", "POST"])
@farmer_required
def weather_records():
    farmer = current_user.farmer_profile
    my_fields = Field.query.filter_by(farmer_id=farmer.id).all()
    form = WeatherRecordForm()
    form.field_id.choices = [(f.id, f.name) for f in my_fields]
    if request.method == "GET":
        form.observation_date.data = date.today()

    if form.validate_on_submit():
        _get_owned_field_or_404(form.field_id.data)
        record = WeatherRecord(
            field_id=form.field_id.data,
            temperature_c=form.temperature_c.data,
            humidity_percent=form.humidity_percent.data,
            rainfall_mm=form.rainfall_mm.data,
            forecast_summary=form.forecast_summary.data,
            observation_date=form.observation_date.data,
        )
        db.session.add(record)
        db.session.commit()
        flash("Weather observation saved.", "success")
        return redirect(url_for("farmer.weather_records"))

    field_ids = [f.id for f in my_fields]
    records = (
        WeatherRecord.query.filter(WeatherRecord.field_id.in_(field_ids))
        .order_by(WeatherRecord.observation_date.desc())
        .all()
        if field_ids
        else []
    )
    return render_template(
        "farmer/weather.html", form=form, records=records, has_fields=bool(my_fields), fields=my_fields
    )


@farmer_bp.route("/weather/fetch-live", methods=["POST"])
@farmer_required
def fetch_live_weather_route():
    field_id = request.form.get("field_id", type=int)
    if not field_id:
        flash("Please select a field.", "warning")
        return redirect(url_for("farmer.weather_records"))
    _get_owned_field_or_404(field_id)

    try:
        live = fetch_live_weather()
        record = WeatherRecord(
            field_id=field_id,
            temperature_c=live["temperature_c"],
            humidity_percent=live["humidity_percent"],
            rainfall_mm=live["rainfall_mm"],
            forecast_summary=live["forecast_summary"],
            observation_date=live["observation_date"],
        )
        db.session.add(record)
        db.session.commit()
        flash(
            f"Live weather fetched (Debre Tabor): {live['temperature_c']}°C, "
            f"{live['humidity_percent']}% humidity, {live['rainfall_mm']} mm rain ({live['forecast_summary']}).",
            "success",
        )
    except Exception as exc:
        flash(f"Could not fetch live weather (using manual entry): {exc}", "warning")

    return redirect(url_for("farmer.weather_records"))


@farmer_bp.route("/ai-predict", methods=["GET", "POST"])
@farmer_required
def ai_predict():
    farmer = current_user.farmer_profile
    my_fields = Field.query.filter_by(farmer_id=farmer.id).all()
    form = AIPredictionForm()
    form.field_id.choices = [(f.id, f"{f.name} ({f.crop.name if f.crop else 'No Crop'})") for f in my_fields]

    latest_result = None
    if request.method == "GET" and my_fields:
        first_field = my_fields[0]
        last_soil = SoilReading.query.filter_by(field_id=first_field.id).order_by(SoilReading.recorded_at.desc()).first()
        last_weather = WeatherRecord.query.filter_by(field_id=first_field.id).order_by(WeatherRecord.observation_date.desc()).first()
        if last_soil:
            form.soil_moisture.data = last_soil.moisture_percent
        if last_weather:
            form.temperature_c.data = last_weather.temperature_c
            form.humidity_percent.data = last_weather.humidity_percent
            form.rainfall_mm.data = last_weather.rainfall_mm
            form.forecast_summary.data = last_weather.forecast_summary

    if form.validate_on_submit():
        field = _get_owned_field_or_404(form.field_id.data)
        crop = field.crop
        crop_name = crop.name if crop else "Maize"
        opt_min = crop.optimal_moisture_min if crop else 40.0
        opt_max = crop.optimal_moisture_max if crop else 70.0
        water_mm = crop.water_need_mm_per_day if crop else 5.0

        agent = IrrigationAgent()
        result = agent.evaluate(
            data={
                "soil_moisture": form.soil_moisture.data,
                "temperature_c": form.temperature_c.data,
                "humidity_percent": form.humidity_percent.data,
                "rainfall_mm": form.rainfall_mm.data,
                "crop_type": crop_name,
                "growth_stage": field.growth_stage,
                "soil_type": field.soil_type,
            },
            field_size_hectares=field.size_hectares,
            optimal_moisture_min=opt_min,
            optimal_moisture_max=opt_max,
            crop_water_mm_per_day=water_mm,
            forecast_summary=form.forecast_summary.data,
        )

        prediction = AIPrediction(
            field_id=field.id,
            soil_moisture=form.soil_moisture.data,
            temperature_c=form.temperature_c.data,
            humidity_percent=form.humidity_percent.data,
            rainfall_mm=form.rainfall_mm.data,
            crop_type=crop_name,
            growth_stage=field.growth_stage,
            soil_type=field.soil_type,
            ml_prediction=result["ml_prediction"],
            ml_confidence=result["ml_confidence"],
            agent_decision=result["agent_decision"],
            estimated_water_liters=result["estimated_water_liters"],
            explanation=result["explanation"],
        )
        db.session.add(prediction)

        if result["recommended_date"] is not None:
            schedule = IrrigationSchedule(
                field_id=field.id,
                recommended_date=result["recommended_date"],
                time_window=result["time_window"],
                estimated_water_liters=result["estimated_water_liters"],
                status="Scheduled" if result["agent_decision"] == "Irrigate Now" else "Delayed",
                reason=result["explanation"],
            )
            db.session.add(schedule)

        db.session.commit()
        latest_result = prediction
        flash(f"AI Agent Decision: {result['agent_decision']}", "success")

    field_ids = [f.id for f in my_fields]
    predictions = (
        AIPrediction.query.filter(AIPrediction.field_id.in_(field_ids))
        .order_by(AIPrediction.created_at.desc())
        .limit(10)
        .all()
        if field_ids
        else []
    )
    return render_template(
        "farmer/ai_predict.html",
        form=form,
        latest_result=latest_result,
        predictions=predictions,
        has_fields=bool(my_fields),
    )


@farmer_bp.route("/schedules")
@farmer_required
def schedules():
    farmer = current_user.farmer_profile
    field_ids = [f.id for f in Field.query.filter_by(farmer_id=farmer.id).all()]
    items = (
        IrrigationSchedule.query.filter(IrrigationSchedule.field_id.in_(field_ids))
        .order_by(IrrigationSchedule.recommended_date.desc())
        .all()
        if field_ids
        else []
    )
    return render_template("farmer/schedules.html", schedules=items)


@farmer_bp.route("/schedules/<int:schedule_id>/complete", methods=["POST"])
@farmer_required
def complete_schedule(schedule_id: int):
    schedule = db.get_or_404(IrrigationSchedule, schedule_id)
    _get_owned_field_or_404(schedule.field_id)

    schedule.status = "Completed"
    history = IrrigationHistory(
        field_id=schedule.field_id,
        schedule_id=schedule.id,
        irrigation_date=date.today(),
        water_used_liters=schedule.estimated_water_liters,
        duration_minutes=45,
        method="Drip",
        notes="Completed from AI irrigation schedule.",
    )
    db.session.add(history)
    db.session.commit()
    flash("Irrigation marked as completed and logged to history.", "success")
    return redirect(url_for("farmer.schedules"))


@farmer_bp.route("/schedules/<int:schedule_id>/cancel", methods=["POST"])
@farmer_required
def cancel_schedule(schedule_id: int):
    schedule = db.get_or_404(IrrigationSchedule, schedule_id)
    _get_owned_field_or_404(schedule.field_id)
    schedule.status = "Cancelled"
    db.session.commit()
    flash("Irrigation schedule cancelled.", "info")
    return redirect(url_for("farmer.schedules"))


@farmer_bp.route("/history")
@farmer_required
def history():
    farmer = current_user.farmer_profile
    field_ids = [f.id for f in Field.query.filter_by(farmer_id=farmer.id).all()]
    items = (
        IrrigationHistory.query.filter(IrrigationHistory.field_id.in_(field_ids))
        .order_by(IrrigationHistory.irrigation_date.desc())
        .all()
        if field_ids
        else []
    )
    return render_template("farmer/history.html", history=items)


@farmer_bp.route("/sensors")
@farmer_required
def sensors():
    farmer = current_user.farmer_profile
    my_fields = Field.query.filter_by(farmer_id=farmer.id).all()
    selected_field_id = request.args.get("field_id", type=int)
    if not selected_field_id and my_fields:
        selected_field_id = my_fields[0].id
    elif selected_field_id:
        _get_owned_field_or_404(selected_field_id)

    readings = (
        SimulatedSensorReading.query.filter_by(field_id=selected_field_id)
        .order_by(SimulatedSensorReading.recorded_at.desc())
        .limit(20)
        .all()
        if selected_field_id
        else []
    )
    latest = readings[0] if readings else None
    return render_template(
        "farmer/sensors.html",
        fields=my_fields,
        selected_field_id=selected_field_id,
        latest=latest,
        readings=readings,
    )


@farmer_bp.route("/sensors/generate", methods=["POST"])
@farmer_required
def generate_sensor_data():
    data = request.get_json(silent=True) or {}
    field_id = data.get("field_id")
    if not field_id:
        return jsonify({"error": "field_id is required"}), 400
    _get_owned_field_or_404(int(field_id))

    last = (
        SimulatedSensorReading.query.filter_by(field_id=int(field_id))
        .order_by(SimulatedSensorReading.recorded_at.desc())
        .first()
    )
    sim = generate_simulated_reading(last.soil_moisture_percent if last else None)
    record = SimulatedSensorReading(
        field_id=int(field_id),
        soil_moisture_percent=sim["soil_moisture_percent"],
        soil_temperature_c=sim["soil_temperature_c"],
        air_temperature_c=sim["air_temperature_c"],
        air_humidity_percent=sim["air_humidity_percent"],
        label="SIMULATED DATA — NO PHYSICAL SENSOR CONNECTED",
    )
    db.session.add(record)
    db.session.commit()

    return jsonify(
        {
            "id": record.id,
            "field_id": record.field_id,
            "soil_moisture_percent": record.soil_moisture_percent,
            "soil_temperature_c": record.soil_temperature_c,
            "air_temperature_c": record.air_temperature_c,
            "air_humidity_percent": record.air_humidity_percent,
            "label": record.label,
            "recorded_at": record.recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
