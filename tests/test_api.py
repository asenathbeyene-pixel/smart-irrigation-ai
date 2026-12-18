from datetime import date
import pytest

from app import create_app
from config import TestingConfig
from database import db
from models import Crop, Farmer, Field, User


@pytest.fixture
def api_client():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        crop = Crop(name="Maize", optimal_moisture_min=40.0, optimal_moisture_max=70.0, water_need_mm_per_day=5.5, growth_duration_days=115)
        db.session.add(crop)
        u = User(username="api_farmer", email="api@test.com", role="farmer")
        u.set_password("ApiPass123")
        db.session.add(u)
        db.session.flush()
        f = Farmer(user_id=u.id, full_name="API Farmer", region="Debre Tabor")
        db.session.add(f)
        db.session.flush()
        fld = Field(farmer_id=f.id, crop_id=crop.id, name="API Plot", location="Debre Tabor", size_hectares=1.5, soil_type="Loamy", growth_stage="Vegetative", planting_date=date(2026, 10, 1))
        db.session.add(fld)
        db.session.commit()
    return app.test_client()


def test_android_api_full_flow(api_client):
    # Unauthenticated request rejected
    assert api_client.get("/api/fields").status_code == 401

    # Login
    res = api_client.post("/api/login", json={"username": "api_farmer", "password": "ApiPass123"})
    assert res.status_code == 200
    token = res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # List fields
    fields_res = api_client.get("/api/fields", headers=headers)
    assert fields_res.status_code == 200
    assert fields_res.get_json()["fields"][0]["name"] == "API Plot"

    # Generate simulated sensor reading
    sim_res = api_client.post("/api/sensors/generate", json={"field_id": 1}, headers=headers)
    assert sim_res.status_code == 200
    assert sim_res.get_json()["label"] == "SIMULATED DATA — NO PHYSICAL SENSOR CONNECTED"

    # Run AI prediction
    ai_res = api_client.post(
        "/api/ai-predict",
        json={"field_id": 1, "soil_moisture": 25.0, "temperature_c": 29.0, "humidity_percent": 40.0, "rainfall_mm": 0.0},
        headers=headers,
    )
    assert ai_res.status_code == 200
    assert ai_res.get_json()["agent_decision"] == "Irrigate Now"

    # List schedules
    sched_res = api_client.get("/api/schedules", headers=headers)
    assert sched_res.status_code == 200
    assert len(sched_res.get_json()["schedules"]) == 1
