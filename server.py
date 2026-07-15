#!/usr/bin/env python3
"""Token-secured localhost cleanup server for browser-based deletion."""
import json
import os
import secrets
import shutil
import subprocess
import threading
import time
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

HOME = Path.home()

# Directories where deletion is allowed
ALLOWED_PREFIXES = [
    HOME / "Library" / "Caches",
    HOME / "Library" / "Logs",
    HOME / "Library" / "Developer" / "Xcode" / "DerivedData",
    HOME / "Library" / "Developer" / "Xcode" / "Archives",
    HOME / "Library" / "Developer" / "CoreSimulator" / "Caches",
    HOME / "Library" / "Application Support" / "MobileSync" / "Backup",
    HOME / "Library" / "Mail Downloads",
    HOME / ".Trash",
    HOME / "Downloads",
]

# Directories that must never be deleted
BLOCKED = [
    HOME / "Documents",
    HOME / "Desktop",
    HOME / "Applications",
    HOME / ".mac-disk-health",
    Path("/Applications"),
    Path("/System"),
    Path("/usr"),
]

IDLE_TIMEOUT = 600  # 10 minutes


class CleanupHandler(BaseHTTPRequestHandler):
    token = None
    last_activity = None
    scan_data = None

    def log_message(self, format, *args):
        # Log to terminal
        print(f"[cleanup-server] {args[0]}")

    def _send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        CleanupHandler.last_activity = time.time()

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            req = json.loads(body)
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON"}, 400)
            return

        # Validate token
        if req.get("token") != CleanupHandler.token:
            self._send_json({"error": "Invalid token"}, 403)
            return

        if self.path == "/delete":
            self._handle_delete(req)
        elif self.path == "/brew-cleanup":
            self._handle_brew_cleanup()
        elif self.path == "/docker-prune":
            self._handle_docker_prune()
        else:
            self._send_json({"error": "Not found"}, 404)

    def _is_path_allowed(self, path):
        """Check if path is within allowed directories and not blocked."""
        resolved = Path(path).resolve()

        # Must be under HOME
        try:
            resolved.relative_to(HOME)
        except ValueError:
            return False

        # Check blocked list
        for blocked in BLOCKED:
            try:
                resolved.relative_to(blocked)
                return False
            except ValueError:
                continue

        # Check allowed prefixes
        for allowed in ALLOWED_PREFIXES:
            try:
                resolved.relative_to(allowed)
                return True
            except ValueError:
                continue

        # Check orphaned apps (allowed via scan data)
        orphans = CleanupHandler.scan_data.get("orphanedApps", [])
        for orphan in orphans:
            if str(resolved) == orphan.get("path"):
                return True

        return False

    def _handle_delete(self, req):
        path = urllib.parse.unquote(req.get("path", ""))
        if not path:
            self._send_json({"error": "No path specified"}, 400)
            return

        if not self._is_path_allowed(path):
            self._send_json({"error": f"Path not allowed: {path}"}, 403)
            return

        target = Path(path)
        if not target.exists():
            self._send_json({"error": "Path does not exist"}, 404)
            return

        # Get size before deletion
        try:
            if target.is_dir():
                result = subprocess.run(["du", "-sm", str(target)], capture_output=True, text=True, timeout=10)
                freed_mb = int(result.stdout.split()[0])
            else:
                freed_mb = round(target.stat().st_size / (1024 * 1024), 1)
        except Exception:
            freed_mb = 0

        # Delete
        try:
            if target.is_dir():
                shutil.rmtree(str(target))
            else:
                target.unlink()
            print(f"  Deleted: {path} ({freed_mb} MB)")
            self._send_json({"success": True, "freed_mb": freed_mb, "path": path})
        except Exception as e:
            self._send_json({"error": str(e)}, 500)

    def _handle_brew_cleanup(self):
        try:
            result = subprocess.run(["brew", "cleanup"], capture_output=True, text=True, timeout=60)
            print(f"  brew cleanup: {result.stdout[:200]}")
            self._send_json({"success": True, "output": result.stdout[:500]})
        except Exception as e:
            self._send_json({"error": str(e)}, 500)

    def _handle_docker_prune(self):
        try:
            result = subprocess.run(
                ["docker", "system", "prune", "-f"],
                capture_output=True, text=True, timeout=60
            )
            print(f"  docker prune: {result.stdout[:200]}")
            self._send_json({"success": True, "output": result.stdout[:500]})
        except Exception as e:
            self._send_json({"error": str(e)}, 500)


def _idle_watchdog(server):
    """Shut down server after IDLE_TIMEOUT seconds of inactivity."""
    while True:
        time.sleep(30)
        if time.time() - CleanupHandler.last_activity > IDLE_TIMEOUT:
            print("[cleanup-server] Idle timeout — shutting down.")
            server.shutdown()
            break


def start_cleanup_server(scan_data):
    """Start the cleanup server. Returns (port, token)."""
    token = secrets.token_urlsafe(32)
    CleanupHandler.token = token
    CleanupHandler.last_activity = time.time()
    CleanupHandler.scan_data = scan_data

    # Find a free port
    server = HTTPServer(("127.0.0.1", 0), CleanupHandler)
    port = server.server_address[1]

    # Start server in background thread
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    # Start idle watchdog
    watchdog = threading.Thread(target=_idle_watchdog, args=(server,), daemon=True)
    watchdog.start()

    return port, token
