#!/usr/bin/env python3
"""Multi-profile detection across Chrome, Brave, and Firefox."""
from scanners.utils import get_size_mb, HOME

def scan():
    """Returns {"browserProfiles": [{"browser": str, "profile": str, "mb": int, "cache_mb": int, "path": str}, ...]}"""
    profiles = []

    try:
        # Chrome profiles
        try:
            chrome_base = HOME / "Library" / "Application Support" / "Google" / "Chrome"
            if chrome_base.is_dir():
                _scan_chromium(chrome_base, "Chrome", profiles)
        except Exception:
            pass

        # Brave profiles
        try:
            brave_base = HOME / "Library" / "Application Support" / "BraveSoftware" / "Brave-Browser"
            if brave_base.is_dir():
                _scan_chromium(brave_base, "Brave", profiles)
        except Exception:
            pass

        # Firefox profiles
        try:
            ff_base = HOME / "Library" / "Application Support" / "Firefox" / "Profiles"
            if ff_base.is_dir():
                for p in ff_base.iterdir():
                    if p.is_dir():
                        mb = get_size_mb(p)
                        cache_dir = HOME / "Library" / "Caches" / "Firefox" / "Profiles" / p.name / "cache2"
                        cache_mb = get_size_mb(cache_dir) if cache_dir.is_dir() else 0
                        profiles.append({
                            "browser": "Firefox",
                            "profile": p.name,
                            "mb": mb,
                            "cache_mb": cache_mb,
                            "path": str(p),
                        })
        except Exception:
            pass
    except Exception:
        pass

    profiles.sort(key=lambda x: x["mb"], reverse=True)
    return {"browserProfiles": profiles}


def _scan_chromium(base, browser_name, profiles):
    """Scan a Chromium-based browser for profiles."""
    # Default profile
    default = base / "Default"
    if default.is_dir():
        mb = get_size_mb(default)
        cache_dir = base / "Default" / "Cache"
        cache_mb = get_size_mb(cache_dir) if cache_dir.is_dir() else 0
        profiles.append({
            "browser": browser_name,
            "profile": "Default",
            "mb": mb,
            "cache_mb": cache_mb,
            "path": str(default),
        })

    # Additional profiles (Profile 1, Profile 2, etc.)
    for d in base.iterdir():
        if d.is_dir() and d.name.startswith("Profile "):
            mb = get_size_mb(d)
            cache_dir = d / "Cache"
            cache_mb = get_size_mb(cache_dir) if cache_dir.is_dir() else 0
            profiles.append({
                "browser": browser_name,
                "profile": d.name,
                "mb": mb,
                "cache_mb": cache_mb,
                "path": str(d),
            })
