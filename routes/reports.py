import csv
import io
from flask import Blueprint, render_template, Response
from flask_login import login_required, current_user

from models import (
    Field,
    IrrigationSchedule,
    IrrigationHistory,
    AIPrediction,
)

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _get_scoped_data():
    if current_user.is_admin:
        fields = Field.query.all()
        schedules = IrrigationSchedule.query.order_by(IrrigationSchedule.recommended_date.desc()).all()
        history = IrrigationHistory.query.order_by(IrrigationHistory.irrigation_date.desc()).all()
        predictions = AIPrediction.query.order_by(AIPrediction.created_at.desc()).all()
    else:
        farmer_id = current_user.farmer_profile.id
        fields = Field.query.filter_by(farmer_id=farmer_id).all()
        field_ids = [f.id for f in fields]
        schedules = (
            IrrigationSchedule.query.filter(IrrigationSchedule.field_id.in_(field_ids))
            .order_by(IrrigationSchedule.recommended_date.desc())
            .all()
            if field_ids
            else []
        )
        history = (
            IrrigationHistory.query.filter(IrrigationHistory.field_id.in_(field_ids))
            .order_by(IrrigationHistory.irrigation_date.desc())
            .all()
            if field_ids
            else []
        )
        predictions = (
            AIPrediction.query.filter(AIPrediction.field_id.in_(field_ids))
            .order_by(AIPrediction.created_at.desc())
            .all()
            if field_ids
            else []
        )
    return fields, schedules, history, predictions


@reports_bp.route("/")
@login_required
def index():
    fields, schedules, history, predictions = _get_scoped_data()
    total_water = sum(h.water_used_liters for h in history)
    return render_template(
        "reports.html",
        fields=fields,
        schedules=schedules,
        history=history,
        predictions=predictions,
        total_water=total_water,
    )


@reports_bp.route("/export/<report_type>")
@login_required
def export_csv(report_type: str):
    fields, schedules, history, predictions = _get_scoped_data()
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == "history":
        writer.writerow(["ID", "Field", "Date", "Water Used (L)", "Duration (min)", "Method", "Notes"])
        for h in history:
            writer.writerow([h.id, h.field.name, h.irrigation_date, h.water_used_liters, h.duration_minutes, h.method, h.notes or ""])
    elif report_type == "schedules":
        writer.writerow(["ID", "Field", "Recommended Date", "Time Window", "Estimated Water (L)", "Status", "Reason"])
        for s in schedules:
            writer.writerow([s.id, s.field.name, s.recommended_date, s.time_window, s.estimated_water_liters, s.status, s.reason])
    elif report_type == "predictions":
        writer.writerow(["ID", "Field", "Moisture %", "Temp C", "Humidity %", "Rain mm", "ML Prediction", "Confidence", "Agent Decision", "Water (L)", "Created At"])
        for p in predictions:
            writer.writerow([p.id, p.field.name, p.soil_moisture, p.temperature_c, p.humidity_percent, p.rainfall_mm, p.ml_prediction, p.ml_confidence, p.agent_decision, p.estimated_water_liters, p.created_at])
    else:
        writer.writerow(["ID", "Field Name", "Location", "Size (ha)", "Soil Type", "Crop", "Growth Stage", "Planting Date"])
        for f in fields:
            writer.writerow([f.id, f.name, f.location, f.size_hectares, f.soil_type, f.crop.name if f.crop else "N/A", f.growth_stage, f.planting_date])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=smart_irrigation_{report_type}.csv"},
    )
