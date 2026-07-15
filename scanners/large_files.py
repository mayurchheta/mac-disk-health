#!/usr/bin/env python3
"""Large file finder in Downloads (>5MB)."""
from scanners.utils import HOME


def scan():
    """Returns {"largeFiles": [{"name": str, "mb": float, "path": str}, ...]}"""
    try:
        dl_dir = HOME / "Downloads"
        large_files = []
        if dl_dir.is_dir():
            for f in dl_dir.iterdir():
                if f.is_file():
                    try:
                        sz = f.stat().st_size
                    except Exception:
                        continue
                    if sz > 5 * 1024 * 1024:
                        mb = round(sz / (1024 * 1024), 1)
                        large_files.append({"name": f.name, "mb": mb, "path": str(f)})
        large_files.sort(key=lambda x: x["mb"], reverse=True)
        large_files = large_files[:20]
        return {"largeFiles": large_files}
    except Exception:
        return {"largeFiles": []}
