#!/usr/bin/env python3
"""Homebrew old versions and stale downloads scanner."""
from scanners.utils import run, get_size_mb

def scan():
    """Returns {"homebrew": {"installed": bool, "cache_mb": int, "cache_path": str, "total": int, "items": [...]}}"""
    which = run("which brew")
    if not which:
        return {"homebrew": {"installed": False, "cache_mb": 0, "total": 0, "items": []}}

    cache_path = run("brew --cache 2>/dev/null", timeout=10)
    cache_mb = get_size_mb(cache_path) if cache_path else 0

    # Count outdated/old versions
    cleanup_preview = run("brew cleanup -n 2>/dev/null", timeout=30)
    cleanup_count = len([l for l in cleanup_preview.split("\n") if l.strip()]) if cleanup_preview else 0

    items = []
    if cache_mb > 0:
        items.append({"name": "Homebrew Download Cache", "mb": cache_mb, "path": cache_path, "safe": True})

    return {
        "homebrew": {
            "installed": True,
            "cache_mb": cache_mb,
            "cleanup_count": cleanup_count,
            "total": cache_mb,
            "items": items,
        }
    }
