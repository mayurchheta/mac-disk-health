#!/usr/bin/env python3
"""RAM, memory pressure, and swap scanner."""
from scanners.utils import run


def scan():
    """Returns {"ram": {total, used, free, active, inactive, wired, compressed, pressure_free, swap_used, swap_total}}"""
    try:
        phys = run("sysctl -n hw.memsize")
        total_ram_mb = int(phys) // (1024 * 1024) if phys else 8192
        vm_lines = run("vm_stat").split("\n")
        page_size = 16384
        vm = {}
        for line in vm_lines:
            if ":" in line:
                parts = line.split(":")
                key = parts[0].strip().lower()
                val = parts[1].strip().rstrip(".")
                try:
                    vm[key] = int(val)
                except ValueError:
                    pass

        free_pages = vm.get("pages free", 0)
        active_pages = vm.get("pages active", 0)
        inactive_pages = vm.get("pages inactive", 0)
        wired = vm.get("pages wired down", 0)
        compressed = vm.get("pages occupied by compressor", 0)

        free_mb = (free_pages * page_size) // (1024 * 1024)
        active_mb = (active_pages * page_size) // (1024 * 1024)
        inactive_mb = (inactive_pages * page_size) // (1024 * 1024)
        wired_mb = (wired * page_size) // (1024 * 1024)
        compressed_mb = (compressed * page_size) // (1024 * 1024)
        used_mb = total_ram_mb - free_mb

        mp = run("memory_pressure")
        pressure_pct = 50
        for line in mp.split("\n"):
            if "free percentage" in line:
                try:
                    pressure_pct = int(line.split(":")[1].strip().replace("%", ""))
                except (ValueError, IndexError):
                    pass

        swap_line = run("sysctl vm.swapusage")
        swap_used = "0M"
        swap_total = "0M"
        if swap_line:
            parts = swap_line.split()
            for i, p in enumerate(parts):
                if p == "total" and i + 2 < len(parts):
                    swap_total = parts[i + 2]
                if p == "used" and i + 2 < len(parts):
                    swap_used = parts[i + 2]

        return {
            "ram": {
                "total": total_ram_mb,
                "used": used_mb,
                "free": free_mb,
                "active": active_mb,
                "inactive": inactive_mb,
                "wired": wired_mb,
                "compressed": compressed_mb,
                "pressure_free": pressure_pct,
                "swap_used": swap_used,
                "swap_total": swap_total,
            }
        }
    except Exception:
        return {
            "ram": {
                "total": 8192,
                "used": 0,
                "free": 8192,
                "active": 0,
                "inactive": 0,
                "wired": 0,
                "compressed": 0,
                "pressure_free": 50,
                "swap_used": "0M",
                "swap_total": "0M",
            }
        }
