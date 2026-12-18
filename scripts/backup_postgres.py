"""
PostgreSQL backup script using pg_dump and pg_restore --list verification.
"""

import os
import subprocess
from datetime import datetime
from pathlib import Path

from config import BASE_DIR


def prune_old_dumps(backup_dir: Path, keep: int = 14) -> list[Path]:
    dumps = sorted(
        backup_dir.glob("pg_irrigation_*.dump"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    removed = []
    for old_file in dumps[keep:]:
        old_file.unlink()
        removed.append(old_file)
    return removed


def create_postgres_backup(
    database_url: str | None = None,
    backup_dir: Path | None = None,
    keep: int = 14,
) -> Path:
    url = database_url or os.environ.get("DATABASE_URL", "")
    if not url.startswith("postgresql"):
        raise ValueError("DATABASE_URL must be a PostgreSQL connection string.")

    dest_dir = Path(backup_dir) if backup_dir else Path(BASE_DIR) / "backups"
    dest_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = dest_dir / f"pg_irrigation_{timestamp}.dump"

    subprocess.run(
        ["pg_dump", "-Fc", "-f", str(dest), url],
        check=True,
    )
    subprocess.run(
        ["pg_restore", "--list", str(dest)],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    prune_old_dumps(dest_dir, keep=keep)
    return dest


if __name__ == "__main__":
    dump_path = create_postgres_backup()
    print(f"PostgreSQL backup created and verified: {dump_path}")
