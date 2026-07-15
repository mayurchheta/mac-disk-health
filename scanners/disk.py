#!/usr/bin/env python3
"""Disk usage scanner using df."""
from scanners.utils import run


def scan():
    """Returns {"disk": {"total": str, "used": str, "avail": str, "pct": int}, "folders": dict}"""
    try:
        df_out = run("df -h /").split("\n")[1].split()
        disk = {
            "total": df_out[1],
            "used": df_out[2],
            "avail": df_out[3],
            "pct": int(df_out[4].replace("%", "")),
        }
    except Exception:
        disk = {"total": "?", "used": "?", "avail": "?", "pct": 0}

    from scanners.utils import get_size_mb, HOME
    folders = {}
    for name, path in [
        ("Downloads", HOME / "Downloads"),
        ("Caches", HOME / "Library" / "Caches"),
        ("Documents", HOME / "Documents"),
        ("Desktop", HOME / "Desktop"),
        ("Logs", HOME / "Library" / "Logs"),
    ]:
        try:
            folders[name] = get_size_mb(path)
        except Exception:
            folders[name] = 0

    return {"disk": disk, "folders": folders}
