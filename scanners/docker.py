#!/usr/bin/env python3
"""Docker images, containers, and volumes scanner."""
import json as json_mod
from scanners.utils import run

def scan():
    """Returns {"docker": {"installed": bool, "total": int, "items": [...]}}"""
    # Check if docker CLI exists
    which = run("which docker")
    if not which:
        return {"docker": {"installed": False, "total": 0, "items": []}}

    # Check if docker daemon is running
    ping = run("docker info 2>/dev/null", timeout=5)
    if not ping:
        return {"docker": {"installed": True, "total": 0, "items": [], "daemon_running": False}}

    items = []

    # Images
    images_raw = run("docker system df --format '{{.Type}}\\t{{.Size}}' 2>/dev/null", timeout=10)
    for line in images_raw.split("\n"):
        if line.strip():
            parts = line.split("\t")
            if len(parts) == 2:
                items.append({"name": f"Docker {parts[0]}", "size_str": parts[1], "path": f"docker:{parts[0].lower()}", "safe": False})

    # Total disk usage
    total_raw = run("docker system df --format '{{.Size}}' 2>/dev/null", timeout=10)
    # Parse total from docker system df
    df_raw = run("docker system df 2>/dev/null", timeout=10)
    total_mb = 0
    for line in df_raw.split("\n")[1:]:  # skip header
        parts = line.split()
        if len(parts) >= 4:
            size_str = parts[3]
            # Parse size like "2.5GB", "500MB", "100kB"
            try:
                if "GB" in size_str:
                    total_mb += int(float(size_str.replace("GB", "")) * 1024)
                elif "MB" in size_str:
                    total_mb += int(float(size_str.replace("MB", "")))
            except ValueError:
                pass

    return {
        "docker": {
            "installed": True,
            "daemon_running": True,
            "total": total_mb,
            "items": items,
        }
    }
