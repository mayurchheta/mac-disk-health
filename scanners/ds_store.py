#!/usr/bin/env python3
""".DS_Store file counter across home directory."""
from scanners.utils import run, HOME

def scan():
    """Returns {"dsStore": {"count": int, "total_kb": int}}"""
    count = 0
    total_kb = 0

    try:
        # Use find to count .DS_Store files — limit search depth to avoid slowness
        result = run(f"find '{HOME}' -maxdepth 5 -name .DS_Store -type f 2>/dev/null | wc -l", timeout=30)
        try:
            count = int(result.strip())
        except ValueError:
            pass

        # Each .DS_Store is typically 6-12KB, estimate total
        total_kb = count * 8  # rough average
    except Exception:
        pass

    return {"dsStore": {"count": count, "total_kb": total_kb}}
