from flask import session
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
    FloatField,
    IntegerField,
    SelectField,
    DateField,
    TextAreaField,
)
from wtforms.validators import DataRequired, InputRequired, Email, EqualTo, Length, NumberRange, Optional
from services.i18n import get_translation


class _L:
    """Lazy translation wrapper for WTForms labels."""

    def __init__(self, key: str):
        self.key = key

    def __str__(self) -> str:
        try:
            lang = session.get("lang", "en")
        except RuntimeError:
            lang = "en"
        return get_translation(lang, self.key)


SOIL_TYPES = [("Sandy", "Sandy"), ("Loamy", "Loamy"), ("Clay", "Clay"), ("Silty", "Silty"), ("Peaty", "Peaty")]
GROWTH_STAGES = [
    ("Initial", "Initial"),
    ("Vegetative", "Vegetative"),
    ("Flowering", "Flowering"),
    ("Maturity", "Maturity"),
]
FORECAST_OPTIONS = [
    ("Clear", "Clear"),
    ("Cloudy", "Cloudy"),
    ("Light Rain", "Light Rain"),
    ("Heavy Rain", "Heavy Rain"),
]


class LoginForm(FlaskForm):
    username = StringField(_L("lbl_username"), validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField(_L("lbl_password"), validators=[DataRequired()])
    submit = SubmitField(_L("login_title"))


class FarmerRegistrationForm(FlaskForm):
    username = StringField(_L("lbl_username"), validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField(_L("lbl_email"), validators=[DataRequired(), Email(), Length(max=120)])
    full_name = StringField(_L("lbl_full_name"), validators=[DataRequired(), Length(min=2, max=120)])
    phone = StringField(_L("lbl_phone"), validators=[Optional(), Length(max=30)])
    region = StringField(_L("lbl_region"), validators=[Optional(), Length(max=100)])
    experience_years = IntegerField(
        _L("lbl_experience"),
        validators=[Optional(), NumberRange(min=0, max=80)],
        default=0,
    )
    password = PasswordField(_L("lbl_password"), validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField(
        _L("lbl_confirm_password"),
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField(_L("register_title"))


class ProfileForm(FlaskForm):
    email = StringField(_L("lbl_email"), validators=[DataRequired(), Email(), Length(max=120)])
    full_name = StringField(_L("lbl_full_name"), validators=[Optional(), Length(min=2, max=120)])
    phone = StringField(_L("lbl_phone"), validators=[Optional(), Length(max=30)])
    region = StringField(_L("lbl_region"), validators=[Optional(), Length(max=100)])
    experience_years = IntegerField(
        _L("lbl_experience"), validators=[Optional(), NumberRange(min=0, max=80)]
    )
    submit = SubmitField(_L("profile_title"))


class FieldForm(FlaskForm):
    name = StringField(_L("col_name"), validators=[DataRequired(), Length(min=2, max=100)])
    location = StringField(_L("col_location"), validators=[DataRequired(), Length(min=2, max=120)])
    size_hectares = FloatField(
        _L("col_size_ha"), validators=[DataRequired(), NumberRange(min=0.05, max=10000)]
    )
    soil_type = SelectField(_L("col_soil"), choices=SOIL_TYPES, validators=[DataRequired()])
    crop_id = SelectField(_L("col_crop"), coerce=int, validators=[DataRequired()])
    growth_stage = SelectField(_L("col_stage"), choices=GROWTH_STAGES, validators=[DataRequired()])
    planting_date = DateField(_L("col_date"), validators=[DataRequired()])
    submit = SubmitField(_L("add_new_field"))


class CropForm(FlaskForm):
    name = StringField(_L("col_crop"), validators=[DataRequired(), Length(min=2, max=80)])
    optimal_moisture_min = FloatField(
        _L("lbl_opt_moist_min"), validators=[DataRequired(), NumberRange(min=5, max=95)]
    )
    optimal_moisture_max = FloatField(
        _L("lbl_opt_moist_max"), validators=[DataRequired(), NumberRange(min=10, max=100)]
    )
    water_need_mm_per_day = FloatField(
        _L("lbl_water_need"), validators=[DataRequired(), NumberRange(min=0.5, max=25)]
    )
    growth_duration_days = IntegerField(
        _L("lbl_growth_days"), validators=[DataRequired(), NumberRange(min=20, max=365)]
    )
    description = TextAreaField(_L("lbl_notes"), validators=[Optional(), Length(max=500)])
    submit = SubmitField(_L("add_crop"))


class SoilReadingForm(FlaskForm):
    field_id = SelectField(_L("lbl_field"), coerce=int, validators=[DataRequired()])
    moisture_percent = FloatField(
        _L("lbl_moisture"), validators=[InputRequired(), NumberRange(min=0, max=100)]
    )
    soil_temperature_c = FloatField(
        _L("lbl_soil_temp"), validators=[Optional(), NumberRange(min=-10, max=60)]
    )
    ph_level = FloatField(_L("lbl_ph"), validators=[Optional(), NumberRange(min=3.0, max=10.0)])
    notes = StringField(_L("lbl_notes"), validators=[Optional(), Length(max=255)])
    submit = SubmitField(_L("enter_soil_reading"))


class WeatherRecordForm(FlaskForm):
    field_id = SelectField(_L("lbl_field"), coerce=int, validators=[DataRequired()])
    temperature_c = FloatField(
        _L("lbl_temp"), validators=[InputRequired(), NumberRange(min=-10, max=55)]
    )
    humidity_percent = FloatField(
        _L("lbl_humidity"), validators=[InputRequired(), NumberRange(min=0, max=100)]
    )
    rainfall_mm = FloatField(
        _L("lbl_rainfall"), validators=[InputRequired(), NumberRange(min=0, max=500)]
    )
    forecast_summary = SelectField(_L("lbl_forecast"), choices=FORECAST_OPTIONS, validators=[DataRequired()])
    observation_date = DateField(_L("lbl_obs_date"), validators=[DataRequired()])
    submit = SubmitField(_L("log_weather_data"))


class AIPredictionForm(FlaskForm):
    field_id = SelectField(_L("lbl_field"), coerce=int, validators=[DataRequired()])
    soil_moisture = FloatField(
        _L("lbl_moisture"), validators=[InputRequired(), NumberRange(min=0, max=100)]
    )
    temperature_c = FloatField(
        _L("lbl_temp"), validators=[InputRequired(), NumberRange(min=-10, max=55)]
    )
    humidity_percent = FloatField(
        _L("lbl_humidity"), validators=[InputRequired(), NumberRange(min=0, max=100)]
    )
    rainfall_mm = FloatField(
        _L("lbl_rainfall"), validators=[InputRequired(), NumberRange(min=0, max=500)]
    )
    forecast_summary = SelectField(_L("lbl_forecast"), choices=FORECAST_OPTIONS, validators=[DataRequired()])
    submit = SubmitField(_L("run_ai_agent"))
