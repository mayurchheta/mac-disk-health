#!/usr/bin/env python3
"""Detect ~/Library/Application Support dirs with no matching .app in /Applications."""
from pathlib import Path
from scanners.utils import get_size_mb, HOME

def scan():
    """Returns {"orphanedApps": [{"name": str, "mb": int, "path": str, "safe": bool}, ...]}"""
    orphans = []

    try:
        app_support = HOME / "Library" / "Application Support"
        applications = Path("/Applications")

        # Build set of installed app names (lowercase, without .app)
        installed = set()
        if applications.is_dir():
            try:
                for app in applications.iterdir():
                    if app.suffix == ".app":
                        installed.add(app.stem.lower())
            except Exception:
                pass
            # Also check ~/Applications
            try:
                user_apps = HOME / "Applications"
                if user_apps.is_dir():
                    for app in user_apps.iterdir():
                        if app.suffix == ".app":
                            installed.add(app.stem.lower())
            except Exception:
                pass

        # Known system/framework dirs to skip — these are not orphaned apps
        skip = {
            "apple", "com.apple", "addressbook", "callhistory", "cloudkit",
            "coredata", "dock", "icdd", "knowledge", "mobilesync",
            "appstore", "pkinstallsandboxmanager", "siri", "spotlight",
        }

        if app_support.is_dir():
            try:
                for d in app_support.iterdir():
                    if not d.is_dir() or d.name.startswith("."):
                        continue
                    name_lower = d.name.lower()
                    # Skip Apple/system dirs
                    if any(s in name_lower for s in skip):
                        continue
                    # Skip if a matching app exists (fuzzy: check if app name contains dir name or vice versa)
                    matched = False
                    for app_name in installed:
                        if name_lower in app_name or app_name in name_lower:
                            matched = True
                            break
                    if not matched:
                        mb = get_size_mb(d)
                        if mb > 5:
                            orphans.append({"name": d.name, "mb": mb, "path": str(d), "safe": False})
            except Exception:
                pass
    except Exception:
        pass

    orphans.sort(key=lambda x: x["mb"], reverse=True)
    orphans = orphans[:25]
    return {"orphanedApps": orphans}
