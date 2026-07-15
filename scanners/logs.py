#!/usr/bin/env python3
"""~/Library/Logs scanner — per-app breakdown, flags orphaned app logs."""
from pathlib import Path
from scanners.utils import get_size_mb, HOME

def scan():
    """Returns {"logs": {"total": int, "items": [{"name": str, "mb": int, "path": str, "safe": bool, "orphaned": bool}, ...]}}"""
    items = []

    try:
        logs_dir = HOME / "Library" / "Logs"
        applications = Path("/Applications")

        # Build installed app set for orphan detection
        installed = set()
        if applications.is_dir():
            try:
                for app in applications.iterdir():
                    if app.suffix == ".app":
                        installed.add(app.stem.lower())
            except Exception:
                pass

        if logs_dir.is_dir():
            try:
                for d in logs_dir.iterdir():
                    if d.is_dir():
                        mb = get_size_mb(d)
                        if mb > 1:
                            # Check if this log dir's app is still installed
                            name_lower = d.name.lower()
                            orphaned = not any(name_lower in app or app in name_lower for app in installed)
                            items.append({
                                "name": d.name,
                                "mb": mb,
                                "path": str(d),
                                "safe": True,
                                "orphaned": orphaned,
                            })
            except Exception:
                pass
    except Exception:
        pass

    items.sort(key=lambda x: x["mb"], reverse=True)
    total = sum(i["mb"] for i in items)
    return {"logs": {"total": total, "items": items}}
