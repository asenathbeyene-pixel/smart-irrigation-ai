from datetime import date
import pytest

from app import create_app
from config import TestingConfig
from database import db
from models import User, Farmer, Crop, Field, SoilReading, IrrigationSchedule
from services.irrigation_agent import IrrigationAgent


@pytest.fixture
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        db.create_all()
        crop = Crop(
            name="Maize",
            optimal_moisture_min=40.0,
            optimal_moisture_max=70.0,
            water_need_mm_per_day=5.5,
            growth_duration_days=115,
        )
        db.session.add(crop)

        admin = User(username="admin_test", email="admin@test.com", role="admin")
        admin.set_password("AdminPass123")
        db.session.add(admin)

        farmer_user = User(username="farmer1", email="f1@test.com", role="farmer")
        farmer_user.set_password("FarmerPass123")
        db.session.add(farmer_user)
        db.session.flush()
        farmer1 = Farmer(user_id=farmer_user.id, full_name="Farmer One", region="North")
        db.session.add(farmer1)

        farmer2_user = User(username="farmer2", email="f2@test.com", role="farmer")
        farmer2_user.set_password("FarmerPass123")
        db.session.add(farmer2_user)
        db.session.flush()
        farmer2 = Farmer(user_id=farmer2_user.id, full_name="Farmer Two", region="South")
        db.session.add(farmer2)
        db.session.flush()

        field1 = Field(
            farmer_id=farmer1.id,
            crop_id=crop.id,
            name="Field Alpha",
            location="Zone 1",
            size_hectares=2.0,
            soil_type="Loamy",
            growth_stage="Vegetative",
            planting_date=date(2026, 10, 1),
        )
        db.session.add(field1)
        db.session.commit()
    yield application


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=True)


def test_public_pages(client):
    assert client.get("/").status_code == 200
    assert client.get("/about").status_code == 200


def test_farmer_registration_and_login(client):
    res = client.post(
        "/register",
        data={
            "username": "newfarmer",
            "email": "new@test.com",
            "full_name": "New Farmer",
            "phone": "123456",
            "region": "East",
            "experience_years": 3,
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Registration successful" in res.data

    res = login(client, "newfarmer", "Password123")
    assert b"Welcome, New Farmer" in res.data


def test_role_based_access_control(client):
    login(client, "farmer1", "FarmerPass123")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/farmer/dashboard").status_code == 200


def test_farmer_data_isolation(client):
    login(client, "farmer2", "FarmerPass123")
    res = client.get("/farmer/fields/1/edit")
    assert res.status_code == 403


def test_admin_permissions_and_crop_management(client):
    login(client, "admin_test", "AdminPass123")
    assert client.get("/admin/dashboard").status_code == 200
    res = client.post(
        "/admin/crops",
        data={
            "name": "Tomato",
            "optimal_moisture_min": 50.0,
            "optimal_moisture_max": 75.0,
            "water_need_mm_per_day": 6.0,
            "growth_duration_days": 95,
            "description": "Test crop",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Tomato" in res.data


def test_soil_weather_ai_and_schedule_flow(client, app):
    login(client, "farmer1", "FarmerPass123")
    res = client.post(
        "/farmer/soil",
        data={"field_id": 1, "moisture_percent": 25.0, "soil_temperature_c": 24.0, "ph_level": 6.5},
        follow_redirects=True,
    )
    assert b"Soil moisture reading recorded" in res.data

    res = client.post(
        "/farmer/weather",
        data={
            "field_id": 1,
            "temperature_c": 30.0,
            "humidity_percent": 40.0,
            "rainfall_mm": 0.0,
            "forecast_summary": "Clear",
            "observation_date": "2026-12-15",
        },
        follow_redirects=True,
    )
    assert b"Weather observation saved" in res.data

    res = client.post(
        "/farmer/ai-predict",
        data={
            "field_id": 1,
            "soil_moisture": 25.0,
            "temperature_c": 30.0,
            "humidity_percent": 40.0,
            "rainfall_mm": 0.0,
            "forecast_summary": "Clear",
        },
        follow_redirects=True,
    )
    assert b"Irrigate Now" in res.data

    with app.app_context():
        schedule = IrrigationSchedule.query.first()
        assert schedule is not None
        schedule_id = schedule.id

    res = client.post(f"/farmer/schedules/{schedule_id}/complete", follow_redirects=True)
    assert b"Irrigation marked as completed" in res.data

    csv_res = client.get("/reports/export/history")
    assert csv_res.status_code == 200
    assert b"Field Alpha" in csv_res.data


def test_irrigation_agent_rules():
    agent = IrrigationAgent()
    missing = agent.validate_inputs({"soil_moisture": 30})
    assert len(missing) > 0

    high_moisture = agent.evaluate(
        {
            "soil_moisture": 80.0,
            "temperature_c": 22.0,
            "humidity_percent": 65.0,
            "rainfall_mm": 0.0,
            "crop_type": "Maize",
            "growth_stage": "Vegetative",
            "soil_type": "Loamy",
        },
        optimal_moisture_min=40.0,
        optimal_moisture_max=70.0,
    )
    assert high_moisture["agent_decision"] == "No Irrigation Needed"


def test_admin_soil_moisture_records_view(client, app):
    with app.app_context():
        farmer2 = Farmer.query.filter_by(full_name="Farmer Two").first()
        crop = Crop.query.first()
        field2 = Field(
            farmer_id=farmer2.id,
            crop_id=crop.id,
            name="Field Beta",
            location="Zone 2",
            size_hectares=1.5,
            soil_type="Sandy",
            growth_stage="Initial",
            planting_date=date(2026, 10, 5),
        )
        db.session.add(field2)
        db.session.flush()
        db.session.add(SoilReading(field_id=1, moisture_percent=33.5, notes="Farmer 1 reading"))
        db.session.add(SoilReading(field_id=field2.id, moisture_percent=58.0, notes="Farmer 2 reading"))
        db.session.commit()

    # Farmer cannot access admin soil readings
    login(client, "farmer1", "FarmerPass123")
    assert client.get("/admin/soil-readings").status_code == 403
    client.get("/logout")

    # Admin can view records from multiple farmers
    login(client, "admin_test", "AdminPass123")
    res = client.get("/admin/soil-readings")
    assert res.status_code == 200
    assert b"Farmer One" in res.data
    assert b"Farmer Two" in res.data
    assert b"Field Alpha" in res.data
    assert b"Field Beta" in res.data


def test_language_switching_and_sensor_simulation(client):
    # Test language switching
    res = client.get("/set-language/am", follow_redirects=True)
    assert res.status_code == 200
    assert "መነሻ".encode("utf-8") in res.data

    res = client.get("/set-language/om", follow_redirects=True)
    assert res.status_code == 200
    assert b"Fuula Duraa" in res.data

    res = client.get("/set-language/en", follow_redirects=True)
    assert res.status_code == 200
    assert b"Home" in res.data

    # Test software-only sensor simulation
    login(client, "farmer1", "FarmerPass123")
    page = client.get("/farmer/sensors")
    assert page.status_code == 200
    assert b"SIMULATED DATA" in page.data

    gen = client.post("/farmer/sensors/generate", json={"field_id": 1})
    assert gen.status_code == 200
    payload = gen.get_json()
    assert payload["label"] == "SIMULATED DATA — NO PHYSICAL SENSOR CONNECTED"
    assert 15.0 <= payload["soil_moisture_percent"] <= 85.0


def test_ai_transparency_and_validation_edge_cases(client):
    from services.irrigation_agent import IrrigationAgent
    from ai.predictor import IrrigationPredictor

    agent = IrrigationAgent()
    # Missing & invalid input handling
    assert len(agent.validate_inputs({})) > 0
    invalid = agent.evaluate(
        {
            "soil_moisture": 150.0,
            "temperature_c": 25.0,
            "humidity_percent": 50.0,
            "rainfall_mm": -5.0,
            "crop_type": "Maize",
            "growth_stage": "Vegetative",
            "soil_type": "Loamy",
        }
    )
    assert invalid["agent_decision"] == "More Information Required"

    # Model availability & synthetic dataset metrics
    metrics = IrrigationPredictor().get_metrics()
    assert "Synthetic Demonstration Dataset" in metrics["dataset_type"]

    # Disclaimer visible on AI predict page
    login(client, "farmer1", "FarmerPass123")
    res = client.get("/farmer/ai-predict")
    assert res.status_code == 200
    assert b"1,200 synthetic records" in res.data


def test_fetch_live_weather_route(client, monkeypatch):
    from datetime import date as dt_date

    def fake_fetch():
        return {
            "temperature_c": 21.5,
            "humidity_percent": 62.0,
            "rainfall_mm": 1.2,
            "forecast_summary": "Light Rain",
            "observation_date": dt_date(2026, 12, 18),
        }

    monkeypatch.setattr("routes.farmer.fetch_live_weather", fake_fetch)
    login(client, "farmer1", "FarmerPass123")
    res = client.post(
        "/farmer/weather/fetch-live",
        data={"field_id": 1},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Live weather fetched (Debre Tabor)" in res.data
    assert b"21.5" in res.data
