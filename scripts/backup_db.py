"""
Safe SQLite database backup script using sqlite3.Connection.backup().

Creates timestamped backups in `backups/`, verifies each backup with
`PRAGMA integrity_check`, and retains only the latest N valid backups.
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from config import BASE_DIR, Config


def get_default_db_path() -> Path:
    """Resolve the SQLite database path from Config.SQLALCHEMY_DATABASE_URI."""
    uri = Config.SQLALCHEMY_DATABASE_URI
    prefix = "sqlite:///"
    if uri.startswith(prefix):
        return Path(uri[len(prefix) :])
    return Path(BASE_DIR) / "instance" / "irrigation.db"


def verify_sqlite_integrity(db_path: Path) -> None:
    """Run PRAGMA integrity_check on the backup database."""
    conn = sqlite3.connect(str(db_path))
    try:
        result = conn.execute("PRAGMA integrity_check;").fetchone()
        if not result or result[0].lower() != "ok":
            raise RuntimeError(f"Integrity check failed for {db_path}: {result}")
    finally:
        conn.close()


def prune_old_backups(backup_dir: Path, keep: int = 14) -> list[Path]:
    """Remove older irrigation_*.db backups beyond the latest `keep` files."""
    if keep < 1:
        return []
    backups = sorted(
        backup_dir.glob("irrigation_*.db"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    removed = []
    for old_file in backups[keep:]:
        old_file.unlink()
        removed.append(old_file)
    return removed


def create_backup(
    source_db: Path | None = None,
    backup_dir: Path | None = None,
    keep: int = 14,
) -> Path:
    """Create a verified SQLite backup and prune older backups."""
    src = Path(source_db) if source_db else get_default_db_path()
    if not src.exists():
        raise FileNotFoundError(f"Source database not found: {src}")

    dest_dir = Path(backup_dir) if backup_dir else Path(BASE_DIR) / "backups"
    dest_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = dest_dir / f"irrigation_{timestamp}.db"
    counter = 1
    while dest.exists():
        dest = dest_dir / f"irrigation_{timestamp}_{counter}.db"
        counter += 1

    src_conn = sqlite3.connect(str(src))
    dest_conn = sqlite3.connect(str(dest))
    try:
        src_conn.backup(dest_conn)
    finally:
        dest_conn.close()
        src_conn.close()

    verify_sqlite_integrity(dest)
    prune_old_backups(dest_dir, keep=keep)
    return dest


if __name__ == "__main__":
    backup_path = create_backup()
    print(f"Backup created and verified: {backup_path}")
