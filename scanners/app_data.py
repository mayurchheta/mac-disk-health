#!/usr/bin/env python3
"""Application data size scanner."""
from scanners.utils import get_size_mb, HOME


def scan():
    """Returns {"appData": [{"name": str, "mb": int, "path": str}, ...]}"""
    try:
        app_paths = [
            ("Google Chrome", HOME / "Library" / "Application Support" / "Google" / "Chrome"),
            ("VS Code", HOME / "Library" / "Application Support" / "Code"),
            ("Brave Browser", HOME / "Library" / "Application Support" / "BraveSoftware"),
            ("Firefox", HOME / "Library" / "Application Support" / "Firefox"),
            ("npm Cache", HOME / ".npm"),
            ("Logs", HOME / "Library" / "Logs"),
        ]
        app_data = []
        for name, path in app_paths:
            try:
                mb = get_size_mb(path)
                if mb > 5:
                    app_data.append({"name": name, "mb": mb, "path": str(path)})
            except Exception:
                continue
        app_data.sort(key=lambda x: x["mb"], reverse=True)
        return {"appData": app_data}
    except Exception:
        return {"appData": []}
