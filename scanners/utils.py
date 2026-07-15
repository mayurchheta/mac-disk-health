#!/usr/bin/env python3
"""Shared utilities for all scanner modules."""
import subprocess
from pathlib import Path

HOME = Path.home()

def run(cmd, timeout=10):
    """Run a shell command and return stdout. Returns empty string on any error."""
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip()
    except Exception:
        return ""

def get_size_mb(path):
    """Get directory/file size in MB using du. Returns 0 on error."""
    try:
        r = subprocess.run(["du", "-sm", str(path)], capture_output=True, text=True, timeout=15)
        return int(r.stdout.split()[0])
    except Exception:
        return 0

def get_size_h(mb):
    """Format MB as human-readable string."""
    if mb >= 1024:
        return f"{mb/1024:.1f} GB"
    return f"{mb} MB"
