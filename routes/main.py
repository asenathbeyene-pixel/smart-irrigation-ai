from flask import Blueprint, render_template, session, redirect, request, url_for
from ai.predictor import IrrigationPredictor
from services.i18n import SUPPORTED_LANGUAGES

main_bp = Blueprint("main", __name__)


@main_bp.route("/set-language/<lang>")
def set_language(lang: str):
    if lang in SUPPORTED_LANGUAGES:
        session["lang"] = lang
    next_url = request.referrer
    if next_url and next_url.startswith(request.host_url):
        return redirect(next_url)
    return redirect(url_for("main.index"))


@main_bp.route("/")
def index():
    return render_template("home.html")


@main_bp.route("/about")
def about():
    predictor = IrrigationPredictor()
    metrics = predictor.get_metrics()
    return render_template("about.html", metrics=metrics)
