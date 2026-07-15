#!/usr/bin/env python3
"""Mail attachment cache scanner."""
from scanners.utils import get_size_mb, HOME

def scan():
    """Returns {"mail": {"total": int, "items": [{"name": str, "mb": int, "path": str, "safe": bool}, ...]}}"""
    items = []

    try:
        mail_dir = HOME / "Library" / "Mail"
        if mail_dir.is_dir():
            # Scan for V* directories (Mail store versions)
            try:
                for v_dir in sorted(mail_dir.iterdir()):
                    if v_dir.is_dir() and v_dir.name.startswith("V"):
                        mb = get_size_mb(v_dir)
                        if mb > 10:
                            items.append({"name": f"Mail Store ({v_dir.name})", "mb": mb, "path": str(v_dir), "safe": False})
            except Exception:
                pass

        # Also check Mail Downloads
        try:
            mail_dl = HOME / "Library" / "Mail Downloads"
            if mail_dl.is_dir():
                mb = get_size_mb(mail_dl)
                if mb > 5:
                    items.append({"name": "Mail Downloads", "mb": mb, "path": str(mail_dl), "safe": True})
        except Exception:
            pass
    except Exception:
        pass

    items.sort(key=lambda x: x["mb"], reverse=True)
    total = sum(i["mb"] for i in items)
    return {"mail": {"total": total, "items": items}}
