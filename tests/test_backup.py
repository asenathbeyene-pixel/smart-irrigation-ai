import os
import sqlite3
import time

from scripts.backup_db import create_backup, verify_sqlite_integrity


def _create_temp_sqlite_db(path):
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, name TEXT);")
    conn.execute("INSERT INTO sample (name) VALUES ('Debre Tabor Plot');")
    conn.commit()
    conn.close()


def test_backup_creation_and_integrity(tmp_path):
    src_db = tmp_path / "test_source.db"
    backup_dir = tmp_path / "backups"
    _create_temp_sqlite_db(src_db)

    backup_file = create_backup(source_db=src_db, backup_dir=backup_dir, keep=14)
    assert backup_file.exists()
    assert backup_file.name.startswith("irrigation_")
    assert backup_file.suffix == ".db"

    verify_sqlite_integrity(backup_file)
    conn = sqlite3.connect(str(backup_file))
    row = conn.execute("SELECT name FROM sample WHERE id = 1;").fetchone()
    conn.close()
    assert row == ("Debre Tabor Plot",)


def test_backup_retention_keeps_latest_14(tmp_path):
    src_db = tmp_path / "test_source.db"
    backup_dir = tmp_path / "backups"
    _create_temp_sqlite_db(src_db)

    created = []
    base_time = time.time() - 100
    for i in range(16):
        b = create_backup(source_db=src_db, backup_dir=backup_dir, keep=14)
        # Ensure distinct mtimes for deterministic ordering
        mtime = base_time + i
        os.utime(b, (mtime, mtime))
        created.append(b)

    remaining = list(backup_dir.glob("irrigation_*.db"))
    assert len(remaining) == 14
    assert created[1] not in remaining
    assert created[-1] in remaining
