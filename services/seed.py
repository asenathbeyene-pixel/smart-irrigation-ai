import os
from datetime import date, timedelta
from database import db
from models import User, Farmer, Crop, Field, SoilReading, WeatherRecord


DEFAULT_CROPS = [
    ("Maize", 40.0, 70.0, 5.5, 115, "Warm-season cereal crop; sensitive to moisture stress at flowering."),
    ("Wheat", 35.0, 65.0, 4.5, 120, "Cool-to-temperate cereal crop with moderate water demand."),
    ("Tomato", 50.0, 75.0, 6.0, 95, "High-value vegetable requiring consistent moisture to prevent blossom-end rot."),
    ("Potato", 48.0, 72.0, 5.5, 105, "Tuber crop sensitive to both drought and waterlogging."),
    ("Onion", 45.0, 68.0, 4.2, 110, "Shallow-rooted bulb crop needing frequent, light irrigation."),
    ("Teff", 38.0, 65.0, 4.0, 100, "Ethiopian highland staple cereal crop (provisional reference parameters)."),
]


def seed_initial_data() -> None:
    """Seed default crops and local development accounts if database is empty."""
    if Crop.query.count() == 0:
        for name, m_min, m_max, water_mm, days, desc in DEFAULT_CROPS:
            db.session.add(
                Crop(
                    name=name,
                    optimal_moisture_min=m_min,
                    optimal_moisture_max=m_max,
                    water_need_mm_per_day=water_mm,
                    growth_duration_days=days,
                    description=desc,
                )
            )
        db.session.commit()

    admin_username = os.environ.get("DEFAULT_ADMIN_USERNAME", "admin")
    admin_password = os.environ.get("DEFAULT_ADMIN_PASSWORD", "Admin@12345")
    if not User.query.filter_by(role="admin").first():
        admin_user = User(
            username=admin_username,
            email="admin@smartirrigation.local",
            role="admin",
            is_active=True,
        )
        admin_user.set_password(admin_password)
        db.session.add(admin_user)
        db.session.commit()

    # Seed one demo farmer for immediate exploration if no farmers exist (skip in production)
    is_prod = os.environ.get("FLASK_ENV") == "production"
    disable_demo = os.environ.get("DISABLE_DEMO_SEED", "false").lower() == "true"
    if Farmer.query.count() == 0 and not is_prod and not disable_demo:
        demo_user = User(
            username="farmer_demo",
            email="farmer@smartirrigation.local",
            role="farmer",
            is_active=True,
        )
        demo_user.set_password(os.environ.get("DEFAULT_FARMER_PASSWORD", "Farmer@12345"))
        db.session.add(demo_user)
        db.session.flush()

        farmer = Farmer(
            user_id=demo_user.id,
            full_name="Abebe Bikila",
            phone="+251-911-000000",
            region="Oromia",
            experience_years=6,
        )
        db.session.add(farmer)
        db.session.flush()

        maize = Crop.query.filter_by(name="Maize").first()
        field = Field(
            farmer_id=farmer.id,
            crop_id=maize.id if maize else None,
            name="North Valley Plot",
            location="Sector A-1",
            size_hectares=2.5,
            soil_type="Loamy",
            growth_stage="Vegetative",
            planting_date=date.today() - timedelta(days=35),
        )
        db.session.add(field)
        db.session.flush()

        db.session.add(
            SoilReading(
                field_id=field.id,
                moisture_percent=36.5,
                soil_temperature_c=23.0,
                ph_level=6.5,
                notes="Initial baseline reading",
            )
        )
        db.session.add(
            WeatherRecord(
                field_id=field.id,
                temperature_c=27.5,
                humidity_percent=48.0,
                rainfall_mm=0.0,
                forecast_summary="Clear",
                observation_date=date.today(),
            )
        )
        db.session.commit()
