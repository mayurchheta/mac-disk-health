#!/usr/bin/env python3
"""Scanner package — each module exports scan() -> dict."""
from datetime import datetime

def scan_all():
    """Run all scanners and return merged data dict."""
    data = {}

    # Import and run each scanner, catching errors per-scanner
    scanner_modules = []
    try:
        from scanners import disk
        scanner_modules.append(("disk", disk))
    except ImportError:
        pass
    try:
        from scanners import memory
        scanner_modules.append(("memory", memory))
    except ImportError:
        pass
    try:
        from scanners import caches
        scanner_modules.append(("caches", caches))
    except ImportError:
        pass
    try:
        from scanners import downloads
        scanner_modules.append(("downloads", downloads))
    except ImportError:
        pass
    try:
        from scanners import large_files
        scanner_modules.append(("large_files", large_files))
    except ImportError:
        pass
    try:
        from scanners import app_data
        scanner_modules.append(("app_data", app_data))
    except ImportError:
        pass
    try:
        from scanners import node_modules
        scanner_modules.append(("node_modules", node_modules))
    except ImportError:
        pass
    try:
        from scanners import explorer
        scanner_modules.append(("explorer", explorer))
    except ImportError:
        pass
    try:
        from scanners import xcode
        scanner_modules.append(("xcode", xcode))
    except ImportError:
        pass
    try:
        from scanners import docker
        scanner_modules.append(("docker", docker))
    except ImportError:
        pass
    try:
        from scanners import homebrew
        scanner_modules.append(("homebrew", homebrew))
    except ImportError:
        pass
    try:
        from scanners import orphaned_apps
        scanner_modules.append(("orphaned_apps", orphaned_apps))
    except ImportError:
        pass
    try:
        from scanners import ios_backups
        scanner_modules.append(("ios_backups", ios_backups))
    except ImportError:
        pass
    try:
        from scanners import trash
        scanner_modules.append(("trash", trash))
    except ImportError:
        pass
    try:
        from scanners import logs
        scanner_modules.append(("logs", logs))
    except ImportError:
        pass
    try:
        from scanners import mail
        scanner_modules.append(("mail", mail))
    except ImportError:
        pass
    try:
        from scanners import browser_profiles
        scanner_modules.append(("browser_profiles", browser_profiles))
    except ImportError:
        pass
    try:
        from scanners import ds_store
        scanner_modules.append(("ds_store", ds_store))
    except ImportError:
        pass

    for name, module in scanner_modules:
        try:
            result = module.scan()
            data.update(result)
        except Exception:
            pass

    data["scanDate"] = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    return data
