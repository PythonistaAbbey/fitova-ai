"""Raw video retention: delete files whose ``delete_after`` has passed.

Runs on API startup, opportunistically before each processing request, and can be
scheduled (cron / worker beat) via ``python -m app.retention``.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .db.models import VideoAsset


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)  # SQLite drops tzinfo


def purge_expired_videos(db: Session, storage_dir: Path, now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    n = 0
    for v in db.scalars(select(VideoAsset).where(VideoAsset.deleted_at.is_(None))):
        if _aware(v.delete_after) <= now:
            (Path(storage_dir) / v.storage_key).unlink(missing_ok=True)
            v.deleted_at = now
            n += 1
    db.commit()
    return n


if __name__ == "__main__":
    from .config import load_settings
    from .db.session import init_db, make_engine

    s = load_settings()
    db = init_db(make_engine(s.database_url))()
    print(f"purged {purge_expired_videos(db, s.storage_dir)} expired video(s)")
