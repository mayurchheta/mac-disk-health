#!/usr/bin/env python3
"""~/.Trash size, item count, and oldest item scanner."""
import os
from datetime import datetime
from scanners.utils import get_size_mb, HOME

def scan():
    """Returns {"trash": {"mb": int, "count": int, "oldest": str|None, "path": str, "items": [...]}}"""
    trash_dir = HOME / ".Trash"
    if not trash_dir.is_dir():
        return {"trash": {"mb": 0, "count": 0, "oldest": None, "path": str(trash_dir), "items": []}}

    mb = get_size_mb(trash_dir)
    count = 0
    oldest_time = None
    oldest_name = None

    try:
        for entry in trash_dir.iterdir():
            count += 1
            try:
                mtime = entry.stat().st_mtime
                if oldest_time is None or mtime < oldest_time:
                    oldest_time = mtime
                    oldest_name = entry.name
            except (PermissionError, OSError):
                continue
    except (PermissionError, OSError):
        pass

    oldest_str = None
    if oldest_time:
        oldest_date = datetime.fromtimestamp(oldest_time)
        days_ago = (datetime.now() - oldest_date).days
        oldest_str = f"{oldest_name} ({days_ago} days old)"

    items = []
    if mb > 0:
        items.append({"name": "Trash", "mb": mb, "path": str(trash_dir), "safe": True})

    return {
        "trash": {
            "mb": mb,
            "count": count,
            "oldest": oldest_str,
            "path": str(trash_dir),
            "items": items,
        }
    }
