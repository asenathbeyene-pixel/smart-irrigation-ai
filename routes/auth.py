from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_user, logout_user, login_required, current_user

from database import db
from models import User, Farmer
from services.forms import LoginForm, FarmerRegistrationForm, ProfileForm

auth_bp = Blueprint("auth", __name__)


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)

    return decorated


def farmer_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.is_admin or not current_user.farmer_profile:
            abort(403)
        return f(*args, **kwargs)

    return decorated


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(
            url_for("admin.dashboard") if current_user.is_admin else url_for("farmer.dashboard")
        )

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("Your account is deactivated. Please contact the administrator.", "danger")
                return render_template("auth/login.html", form=form)
            login_user(user)
            flash("Signed in successfully.", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(
                url_for("admin.dashboard") if user.is_admin else url_for("farmer.dashboard")
            )
        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = FarmerRegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data.strip()).first():
            flash("Username is already taken.", "danger")
            return render_template("auth/register.html", form=form)
        if User.query.filter_by(email=form.email.data.strip().lower()).first():
            flash("Email is already registered.", "danger")
            return render_template("auth/register.html", form=form)

        user = User(
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
            role="farmer",
            is_active=True,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        farmer = Farmer(
            user_id=user.id,
            full_name=form.full_name.data.strip(),
            phone=(form.phone.data or "").strip() or None,
            region=(form.region.data or "").strip() or None,
            experience_years=form.experience_years.data or 0,
        )
        db.session.add(farmer)
        db.session.commit()

        flash("Registration successful! You can now sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    farmer = current_user.farmer_profile

    if request.method == "GET" and farmer:
        form.full_name.data = farmer.full_name
        form.phone.data = farmer.phone
        form.region.data = farmer.region
        form.experience_years.data = farmer.experience_years

    if form.validate_on_submit():
        current_user.email = form.email.data.strip().lower()
        if farmer:
            farmer.full_name = (form.full_name.data or farmer.full_name).strip()
            farmer.phone = (form.phone.data or "").strip() or None
            farmer.region = (form.region.data or "").strip() or None
            farmer.experience_years = form.experience_years.data or 0
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", form=form, farmer=farmer)
