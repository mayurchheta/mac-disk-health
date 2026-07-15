#!/usr/bin/env python3
"""Downloads analyzer — subfolders and file type breakdown."""
from scanners.utils import get_size_mb, HOME


def scan():
    """Returns {"dlFolders": [...], "dlByType": {...}}"""
    try:
        dl_dir = HOME / "Downloads"

        dl_folders = []
        if dl_dir.is_dir():
            for d in sorted(dl_dir.iterdir()):
                if d.is_dir() and not d.name.startswith("."):
                    try:
                        mb = get_size_mb(d)
                        if mb > 10:
                            dl_folders.append({"name": d.name, "mb": mb, "path": str(d)})
                    except Exception:
                        continue
        dl_folders.sort(key=lambda x: x["mb"], reverse=True)
        dl_folders = dl_folders[:25]

        video_ext = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
        image_ext = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".svg", ".psd", ".avif", ".tiff"}
        doc_ext = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".csv", ".md"}
        archive_ext = {".zip", ".rar", ".7z", ".tar", ".gz", ".dmg"}
        audio_ext = {".mp3", ".wav", ".m4a", ".aac", ".mpeg", ".ogg"}
        code_markers = {"package.json", "Cargo.toml", "go.mod", "requirements.txt", "pubspec.yaml"}

        dl_by_type = {"Videos": 0, "Images": 0, "Documents": 0, "Archives": 0, "Code Projects": 0, "Audio": 0, "Other": 0}

        if dl_dir.is_dir():
            for item in dl_dir.iterdir():
                if item.is_file():
                    ext = item.suffix.lower()
                    try:
                        sz = item.stat().st_size // (1024 * 1024)
                    except Exception:
                        sz = 0
                    if ext in video_ext:
                        dl_by_type["Videos"] += sz
                    elif ext in image_ext:
                        dl_by_type["Images"] += sz
                    elif ext in doc_ext:
                        dl_by_type["Documents"] += sz
                    elif ext in archive_ext:
                        dl_by_type["Archives"] += sz
                    elif ext in audio_ext:
                        dl_by_type["Audio"] += sz
                    else:
                        dl_by_type["Other"] += sz
                elif item.is_dir() and not item.name.startswith("."):
                    try:
                        is_code = any((item / m).exists() for m in code_markers)
                    except (PermissionError, OSError):
                        is_code = False
                    if is_code:
                        dl_by_type["Code Projects"] += get_size_mb(item)

        return {"dlFolders": dl_folders, "dlByType": dl_by_type}
    except Exception:
        return {"dlFolders": [], "dlByType": {"Videos": 0, "Images": 0, "Documents": 0, "Archives": 0, "Code Projects": 0, "Audio": 0, "Other": 0}}
