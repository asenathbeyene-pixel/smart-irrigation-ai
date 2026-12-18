"""
Idempotent, transactional SQLite-to-PostgreSQL data migration script.

- Preserves all primary keys and foreign-key relationships across all 9 tables.
- Compares full row contents for any existing primary key; aborts on conflict.
- Runs inside a single target transaction (all-or-nothing).
- Resets PostgreSQL sequences and verifies row counts.
"""

import os
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from database import db
from models import (
    User,
    Farmer,
    Crop,
    Field,
    SoilReading,
    WeatherRecord,
    IrrigationSchedule,
    IrrigationHistory,
    AIPrediction,
)
from scripts.backup_db import create_backup, get_default_db_path

MIGRATION_ORDER = [
    User,
    Farmer,
    Crop,
    Field,
    SoilReading,
    WeatherRecord,
    IrrigationSchedule,
    AIPrediction,
    IrrigationHistory,
]


def _row_to_dict(obj, columns: list[str]) -> dict:
    return {col: getattr(obj, col) for col in columns}


def _normalize_val(val):
    if hasattr(val, "replace") and getattr(val, "tzinfo", None) is not None:
        return val.replace(tzinfo=None)
    return val


def _rows_equal(src_dict: dict, dst_dict: dict, columns: list[str]) -> bool:
    return all(_normalize_val(src_dict[c]) == _normalize_val(dst_dict[c]) for c in columns)


def migrate_database(
    source_sqlite_path: Path | None = None,
    target_database_url: str | None = None,
    create_pre_backup: bool = True,
) -> dict[str, int]:
    """Migrate all 9 tables from SQLite to target PostgreSQL (or test) database."""
    src_path = Path(source_sqlite_path) if source_sqlite_path else get_default_db_path()
    if not src_path.exists():
        raise FileNotFoundError(f"Source SQLite database not found: {src_path}")

    target_url = target_database_url or os.environ.get("DATABASE_URL", "")
    if not target_url:
        raise ValueError("Target DATABASE_URL must be provided.")

    if create_pre_backup:
        create_backup(source_db=src_path)

    src_engine = create_engine(f"sqlite:///{src_path}")
    dst_engine = create_engine(target_url)

    # Ensure target schema exists
    db.metadata.create_all(dst_engine)

    SrcSession = sessionmaker(bind=src_engine)
    DstSession = sessionmaker(bind=dst_engine)

    src_session = SrcSession()
    dst_session = DstSession()
    counts: dict[str, int] = {}

    try:
        for model in MIGRATION_ORDER:
            table_name = model.__tablename__
            columns = [c.name for c in model.__table__.columns]
            src_rows = src_session.query(model).order_by(model.id.asc()).all()

            for src_row in src_rows:
                src_data = _row_to_dict(src_row, columns)
                existing = dst_session.get(model, src_row.id)
                if existing is not None:
                    dst_data = _row_to_dict(existing, columns)
                    if not _rows_equal(src_data, dst_data, columns):
                        raise ValueError(
                            f"Conflict in table '{table_name}' for id={src_row.id}: "
                            "existing target row differs from SQLite source."
                        )
                else:
                    dst_session.add(model(**src_data))

            dst_session.flush()
            counts[table_name] = len(src_rows)

        # Reset PostgreSQL sequences
        if dst_engine.dialect.name == "postgresql":
            for model in MIGRATION_ORDER:
                t = model.__tablename__
                dst_session.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{t}', 'id'), "
                        f"COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM {t};"
                    )
                )

        dst_session.commit()
    except Exception:
        dst_session.rollback()
        raise
    finally:
        src_session.close()
        dst_session.close()

    # Post-migration row-count verification
    verify_session = DstSession()
    try:
        for model in MIGRATION_ORDER:
            t = model.__tablename__
            actual = verify_session.query(model).count()
            if actual < counts[t]:
                raise RuntimeError(
                    f"Verification failed for '{t}': expected >= {counts[t]}, got {actual}"
                )
    finally:
        verify_session.close()

    return counts


if __name__ == "__main__":
    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith("postgresql"):
        raise SystemExit("Error: DATABASE_URL must point to PostgreSQL before running migration.")
    result = migrate_database(target_database_url=url)
    print("Migration completed and verified:", result)
