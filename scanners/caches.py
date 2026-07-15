#!/usr/bin/env python3
"""~/Library/Caches directory scanner."""
from scanners.utils import get_size_mb, HOME


def scan():
    """Returns {"caches": [{"name": str, "mb": int, "path": str}, ...]}"""
    try:
        cache_dir = HOME / "Library" / "Caches"
        caches = []
        if cache_dir.is_dir():
            for d in sorted(cache_dir.iterdir()):
                if d.is_dir():
                    try:
                        mb = get_size_mb(d)
                        if mb > 5:
                            caches.append({"name": d.name, "mb": mb, "path": str(d)})
                    except Exception:
                        continue
        caches.sort(key=lambda x: x["mb"], reverse=True)
        caches = caches[:30]
        return {"caches": caches}
    except Exception:
        return {"caches": []}
