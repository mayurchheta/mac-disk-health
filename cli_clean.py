#!/usr/bin/env python3
"""Interactive terminal cleanup mode."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()

def _fmt(mb):
    if mb >= 1024:
        return f"{mb/1024:.1f} GB"
    return f"{mb} MB"


def _gather_cleanables(data):
    """Build a list of cleanable items from scan data."""
    items = []

    # Caches — always safe
    for c in data.get("caches", []):
        items.append({
            "name": f"Cache: {c['name']}",
            "mb": c["mb"],
            "path": c.get("path", str(HOME / "Library" / "Caches" / c["name"])),
            "precheck": True,
            "category": "caches",
        })

    # Xcode
    for x in data.get("xcode", {}).get("items", []):
        items.append({
            "name": f"Xcode: {x['name']}",
            "mb": x["mb"],
            "path": x["path"],
            "precheck": True,
            "category": "xcode",
        })

    # Homebrew
    for h in data.get("homebrew", {}).get("items", []):
        items.append({
            "name": f"Homebrew: {h['name']}",
            "mb": h["mb"],
            "path": h["path"],
            "precheck": True,
            "category": "homebrew",
        })

    # Trash
    trash = data.get("trash", {})
    if trash.get("mb", 0) > 0:
        items.append({
            "name": f"Trash ({trash.get('count', 0)} items)",
            "mb": trash["mb"],
            "path": trash["path"],
            "precheck": True,
            "category": "trash",
        })

    # Logs
    for l in data.get("logs", {}).get("items", []):
        items.append({
            "name": f"Log: {l['name']}{'  (orphaned)' if l.get('orphaned') else ''}",
            "mb": l["mb"],
            "path": l["path"],
            "precheck": True,
            "category": "logs",
        })

    # iOS Backups — NOT prechecked (risky)
    for b in data.get("iosBackups", {}).get("items", []):
        items.append({
            "name": f"iOS Backup: {b['name']}",
            "mb": b["mb"],
            "path": b["path"],
            "precheck": False,
            "category": "ios_backups",
        })

    # Orphaned apps — NOT prechecked (needs judgment)
    for o in data.get("orphanedApps", []):
        items.append({
            "name": f"Orphaned: {o['name']}",
            "mb": o["mb"],
            "path": o["path"],
            "precheck": False,
            "category": "orphaned",
        })

    # Mail downloads — prechecked if safe
    for m in data.get("mail", {}).get("items", []):
        if m.get("safe"):
            items.append({
                "name": f"Mail: {m['name']}",
                "mb": m["mb"],
                "path": m["path"],
                "precheck": True,
                "category": "mail",
            })

    items.sort(key=lambda x: x["mb"], reverse=True)
    return items


def interactive_cleanup(data):
    """Run interactive cleanup in terminal."""
    items = _gather_cleanables(data)
    if not items:
        print("Nothing to clean up!")
        return

    selected = [i["precheck"] for i in items]

    while True:
        os.system("clear" if os.name != "nt" else "cls")
        total = sum(items[i]["mb"] for i in range(len(items)) if selected[i])
        print(f"\033[1mMac Disk Health — Interactive Cleanup\033[0m\n")
        print(f"Found \033[32m{_fmt(sum(i['mb'] for i in items))}\033[0m of cleanable data:\n")

        for idx, item in enumerate(items):
            check = "\033[32m✓\033[0m" if selected[idx] else " "
            color = "\033[31m" if item["mb"] >= 1024 else "\033[33m" if item["mb"] >= 256 else "\033[32m"
            print(f"  [{idx+1:2d}] {check} {item['name']:<45s} {color}{_fmt(item['mb']):>10s}\033[0m")

        print(f"\n  Selected: \033[1;32m{_fmt(total)}\033[0m")
        print(f"\n  [a] Select all    [n] Select none    [1-{len(items)}] Toggle item")
        print(f"  [c] Clean selected    [q] Quit\n")

        choice = input("> ").strip().lower()

        if choice == "q":
            print("Cancelled.")
            return
        elif choice == "a":
            selected = [True] * len(items)
        elif choice == "n":
            selected = [False] * len(items)
        elif choice == "c":
            to_clean = [items[i] for i in range(len(items)) if selected[i]]
            if not to_clean:
                print("Nothing selected!")
                input("Press Enter to continue...")
                continue

            print(f"\n\033[1;33mAbout to delete {len(to_clean)} items ({_fmt(total)}):\033[0m\n")
            for item in to_clean:
                print(f"  • {item['name']} ({_fmt(item['mb'])})")
            print()
            confirm = input("Type 'yes' to confirm: ").strip().lower()

            if confirm != "yes":
                print("Cancelled.")
                input("Press Enter to continue...")
                continue

            # Perform cleanup
            freed = 0
            for item in to_clean:
                path = Path(item["path"])
                try:
                    if path.is_dir():
                        shutil.rmtree(str(path))
                    elif path.is_file():
                        path.unlink()
                    freed += item["mb"]
                    print(f"  \033[32m✓\033[0m Deleted: {item['name']} ({_fmt(item['mb'])})")
                except Exception as e:
                    print(f"  \033[31m✗\033[0m Failed: {item['name']} — {e}")

            print(f"\n\033[1;32mDone! Freed {_fmt(freed)}.\033[0m")
            return
        else:
            # Try to parse as number for toggle
            try:
                num = int(choice)
                if 1 <= num <= len(items):
                    selected[num - 1] = not selected[num - 1]
            except ValueError:
                pass
