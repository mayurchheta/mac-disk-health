#!/usr/bin/env python3
"""Directory explorer for major user folders."""
from scanners.utils import get_size_mb, HOME


def _scan_dir(path, max_items=30):
    items = []
    if not path.is_dir():
        return items
    for entry in path.iterdir():
        if entry.name.startswith("."):
            continue
        try:
            if entry.is_file():
                sz = entry.stat().st_size // (1024 * 1024)
                items.append({"name": entry.name, "mb": sz, "type": "file", "path": str(entry)})
            elif entry.is_dir():
                mb = get_size_mb(entry)
                items.append({"name": entry.name, "mb": mb, "type": "folder", "path": str(entry)})
        except (PermissionError, OSError):
            continue
    items.sort(key=lambda x: x["mb"], reverse=True)
    return items[:max_items]


def scan():
    """Returns {"explorer": {name: {"path": str, "mb": int, "items": [...]}, ...}}"""
    try:
        explorer_dirs = {}
        for name, path in [
            ("Desktop", HOME / "Desktop"),
            ("Documents", HOME / "Documents"),
            ("Downloads", HOME / "Downloads"),
            ("Movies", HOME / "Movies"),
            ("Music", HOME / "Music"),
            ("Pictures", HOME / "Pictures"),
        ]:
            try:
                explorer_dirs[name] = {
                    "path": str(path),
                    "mb": get_size_mb(path),
                    "items": _scan_dir(path),
                }
            except Exception:
                explorer_dirs[name] = {"path": str(path), "mb": 0, "items": []}
        return {"explorer": explorer_dirs}
    except Exception:
        return {"explorer": {}}
