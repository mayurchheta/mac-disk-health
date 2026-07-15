#!/usr/bin/env python3
"""iOS/iPadOS backup scanner in MobileSync."""
from datetime import datetime
from scanners.utils import get_size_mb, HOME, run

def scan():
    """Returns {"iosBackups": {"total": int, "items": [{"name": str, "mb": int, "path": str, "safe": bool}, ...]}}"""
    items = []

    try:
        backup_dir = HOME / "Library" / "Application Support" / "MobileSync" / "Backup"
        if backup_dir.is_dir():
            try:
                for d in backup_dir.iterdir():
                    if d.is_dir():
                        mb = get_size_mb(d)
                        # Try to get device name from Info.plist
                        name = d.name[:12] + "..."  # UUID-like names, truncate
                        info_plist = d / "Info.plist"
                        if info_plist.exists():
                            try:
                                device_name = run(f"plutil -extract 'Device Name' raw '{info_plist}' 2>/dev/null")
                                last_backup = run(f"plutil -extract 'Last Backup Date' raw '{info_plist}' 2>/dev/null")
                                if device_name:
                                    name = device_name
                                if last_backup:
                                    name += f" ({last_backup[:10]})"
                            except Exception:
                                pass
                        if mb > 0:
                            items.append({"name": name, "mb": mb, "path": str(d), "safe": False})
            except Exception:
                pass
    except Exception:
        pass

    items.sort(key=lambda x: x["mb"], reverse=True)
    total = sum(i["mb"] for i in items)
    return {"iosBackups": {"total": total, "items": items}}
