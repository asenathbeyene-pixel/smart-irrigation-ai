from flask import Blueprint, render_template, redirect, url_for, flash, request
from database import db
from models import (
    User,
    Farmer,
    Crop,
    Field,
    SoilReading,
    IrrigationSchedule,
    IrrigationHistory,
    AIPrediction,
)
from routes.auth import admin_required
from services.forms import CropForm
from ai.predictor import IrrigationPredictor

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    total_farmers = Farmer.query.count()
    total_fields = Field.query.count()
    total_crops = Crop.query.count()
    total_irrigations = IrrigationHistory.query.count()
    total_predictions = AIPrediction.query.count()

    decisions = ["Irrigate Now", "Delay Irrigation", "No Irrigation Needed", "More Information Required"]
    decision_counts = [
        AIPrediction.query.filter_by(agent_decision=d).count() for d in decisions
    ]

    recent_predictions = AIPrediction.query.order_by(AIPrediction.created_at.desc()).limit(6).all()
    recent_history = IrrigationHistory.query.order_by(IrrigationHistory.irrigation_date.desc()).limit(6).all()
    metrics = IrrigationPredictor().get_metrics()

    return render_template(
        "admin/dashboard.html",
        total_farmers=total_farmers,
        total_fields=total_fields,
        total_crops=total_crops,
        total_irrigations=total_irrigations,
        total_predictions=total_predictions,
        decisions=decisions,
        decision_counts=decision_counts,
        recent_predictions=recent_predictions,
        recent_history=recent_history,
        metrics=metrics,
    )


@admin_bp.route("/farmers")
@admin_required
def farmers():
    all_farmers = Farmer.query.order_by(Farmer.created_at.desc()).all()
    return render_template("admin/farmers.html", farmers=all_farmers)


@admin_bp.route("/farmers/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_farmer_status(user_id: int):
    user = db.get_or_404(User, user_id)
    if user.is_admin:
        flash("Cannot deactivate administrator account.", "warning")
        return redirect(url_for("admin.farmers"))
    user.is_active = not user.is_active
    db.session.commit()
    status_label = "activated" if user.is_active else "deactivated"
    flash(f"Farmer account '{user.username}' {status_label}.", "info")
    return redirect(url_for("admin.farmers"))


@admin_bp.route("/crops", methods=["GET", "POST"])
@admin_required
def crops():
    form = CropForm()
    if form.validate_on_submit():
        if Crop.query.filter_by(name=form.name.data.strip()).first():
            flash("A crop with that name already exists.", "danger")
        else:
            crop = Crop(
                name=form.name.data.strip(),
                optimal_moisture_min=form.optimal_moisture_min.data,
                optimal_moisture_max=form.optimal_moisture_max.data,
                water_need_mm_per_day=form.water_need_mm_per_day.data,
                growth_duration_days=form.growth_duration_days.data,
                description=(form.description.data or "").strip() or None,
            )
            db.session.add(crop)
            db.session.commit()
            flash("Crop added to catalog.", "success")
            return redirect(url_for("admin.crops"))

    all_crops = Crop.query.order_by(Crop.name).all()
    return render_template("admin/crops.html", form=form, crops=all_crops)


@admin_bp.route("/crops/<int:crop_id>/delete", methods=["POST"])
@admin_required
def delete_crop(crop_id: int):
    crop = db.get_or_404(Crop, crop_id)
    db.session.delete(crop)
    db.session.commit()
    flash("Crop deleted.", "info")
    return redirect(url_for("admin.crops"))


@admin_bp.route("/fields")
@admin_required
def fields():
    all_fields = Field.query.order_by(Field.created_at.desc()).all()
    return render_template("admin/fields.html", fields=all_fields)


@admin_bp.route("/activities")
@admin_required
def activities():
    schedules = IrrigationSchedule.query.order_by(IrrigationSchedule.recommended_date.desc()).all()
    history = IrrigationHistory.query.order_by(IrrigationHistory.irrigation_date.desc()).all()
    predictions = AIPrediction.query.order_by(AIPrediction.created_at.desc()).all()
    return render_template(
        "admin/activities.html",
        schedules=schedules,
        history=history,
        predictions=predictions,
    )


@admin_bp.route("/soil-readings")
@admin_required
def soil_readings():
    page = request.args.get("page", 1, type=int)
    pagination = SoilReading.query.order_by(SoilReading.recorded_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return render_template("admin/soil_readings.html", pagination=pagination)
