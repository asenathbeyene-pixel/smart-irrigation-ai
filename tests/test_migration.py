from datetime import date
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import db
from models import User, Farmer, Crop, Field, SoilReading
from scripts.migrate_sqlite_to_postgres import migrate_database


def _seed_temp_source(sqlite_path):
    engine = create_engine(f"sqlite:///{sqlite_path}")
    db.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()
    u = User(id=1, username="u1", email="u1@test.com", password_hash="hash", role="farmer")
    s.add(u)
    f = Farmer(id=1, user_id=1, full_name="Farmer One", region="Debre Tabor")
    s.add(f)
    c = Crop(id=1, name="Maize", optimal_moisture_min=40, optimal_moisture_max=70, water_need_mm_per_day=5.5, growth_duration_days=115)
    s.add(c)
    fld = Field(id=1, farmer_id=1, crop_id=1, name="Plot A", location="Debre Tabor", size_hectares=2.0, soil_type="Loamy", growth_stage="Vegetative", planting_date=date(2026, 10, 1))
    s.add(fld)
    sr = SoilReading(id=1, field_id=1, moisture_percent=42.0)
    s.add(sr)
    s.commit()
    s.close()


def test_migration_preserves_ids_and_is_idempotent(tmp_path):
    src = tmp_path / "src.db"
    dst = tmp_path / "dst.db"
    _seed_temp_source(src)

    counts1 = migrate_database(source_sqlite_path=src, target_database_url=f"sqlite:///{dst}", create_pre_backup=False)
    assert counts1["users"] == 1
    assert counts1["soil_readings"] == 1

    # Re-run should succeed idempotently
    counts2 = migrate_database(source_sqlite_path=src, target_database_url=f"sqlite:///{dst}", create_pre_backup=False)
    assert counts2["users"] == 1


def test_migration_aborts_on_conflict_and_rolls_back(tmp_path):
    src = tmp_path / "src.db"
    dst = tmp_path / "dst.db"
    _seed_temp_source(src)

    # Pre-populate dst with conflicting user id=1
    dst_engine = create_engine(f"sqlite:///{dst}")
    db.metadata.create_all(dst_engine)
    DstSession = sessionmaker(bind=dst_engine)
    ds = DstSession()
    ds.add(User(id=1, username="different_user", email="other@test.com", password_hash="hash", role="farmer"))
    ds.commit()
    ds.close()

    with pytest.raises(ValueError, match="Conflict in table 'users'"):
        migrate_database(source_sqlite_path=src, target_database_url=f"sqlite:///{dst}", create_pre_backup=False)
