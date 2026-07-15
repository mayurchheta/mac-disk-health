#!/usr/bin/env python3
"""Xcode DerivedData, Archives, device support, and simulators scanner."""
from scanners.utils import run, get_size_mb, HOME

def scan():
    """Returns {"xcode": {"derivedData": int, "archives": int, "deviceSupport": int, "simulators": int, "total": int, "items": [...]}}"""
    base = HOME / "Library" / "Developer" / "Xcode"
    items = []

    derived = base / "DerivedData"
    derived_mb = get_size_mb(derived) if derived.is_dir() else 0
    if derived_mb > 0:
        items.append({"name": "DerivedData", "mb": derived_mb, "path": str(derived), "safe": True})

    archives = base / "Archives"
    archives_mb = get_size_mb(archives) if archives.is_dir() else 0
    if archives_mb > 0:
        items.append({"name": "Archives", "mb": archives_mb, "path": str(archives), "safe": True})

    device_support = HOME / "Library" / "Developer" / "CoreSimulator" / "Caches"
    ds_mb = get_size_mb(device_support) if device_support.is_dir() else 0
    if ds_mb > 0:
        items.append({"name": "Simulator Caches", "mb": ds_mb, "path": str(device_support), "safe": True})

    # iOS DeviceSupport — old device symbols
    ios_ds = base / "iOS DeviceSupport"
    ios_ds_mb = get_size_mb(ios_ds) if ios_ds.is_dir() else 0
    if ios_ds_mb > 0:
        items.append({"name": "iOS DeviceSupport", "mb": ios_ds_mb, "path": str(ios_ds), "safe": True})

    total = sum(i["mb"] for i in items)
    items.sort(key=lambda x: x["mb"], reverse=True)

    return {
        "xcode": {
            "total": total,
            "items": items,
        }
    }
