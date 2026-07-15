#!/usr/bin/env python3
"""Mac Disk Health — entry point. Orchestrates scans, computes health, generates report."""
import argparse
import json
import sys
import webbrowser
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()

def compute_health(data):
    """Compute health score from scan data. Returns {"score": int, "label": str, "color": str}."""
    score = 100
    disk = data.get("disk", {})
    ram = data.get("ram", {})
    caches = data.get("caches", [])
    node_mods = data.get("nodeMods", [])
    xcode = data.get("xcode", {})
    docker_data = data.get("docker", {})
    trash = data.get("trash", {})
    orphans = data.get("orphanedApps", [])
    logs = data.get("logs", {})

    # Disk usage
    pct = disk.get("pct", 0)
    if pct > 90: score -= 40
    elif pct > 80: score -= 25
    elif pct > 70: score -= 15
    elif pct > 60: score -= 5

    # Memory pressure
    pressure = ram.get("pressure_free", 50)
    if pressure < 20: score -= 30
    elif pressure < 40: score -= 20
    elif pressure < 60: score -= 10

    # Compressor
    compressed = ram.get("compressed", 0)
    if compressed > 3000: score -= 15
    elif compressed > 2000: score -= 10
    elif compressed > 1000: score -= 5

    # Caches
    cache_total = sum(c.get("mb", 0) for c in caches)
    if cache_total > 10000: score -= 10
    elif cache_total > 5000: score -= 5

    # node_modules
    nm_total = sum(n.get("mb", 0) for n in node_mods)
    if nm_total > 5000: score -= 5

    # Xcode
    xcode_total = xcode.get("total", 0)
    if xcode_total > 10000: score -= 10
    elif xcode_total > 5000: score -= 5

    # Docker
    docker_total = docker_data.get("total", 0)
    if docker_total > 10000: score -= 10
    elif docker_total > 5000: score -= 5

    # Trash
    trash_mb = trash.get("mb", 0)
    if trash_mb > 5000: score -= 10
    elif trash_mb > 2000: score -= 5

    # Orphaned apps
    orphan_count = len(orphans)
    if orphan_count > 10: score -= 5
    elif orphan_count > 5: score -= 3

    # Logs
    log_total = logs.get("total", 0) if isinstance(logs, dict) else 0
    if log_total > 2000: score -= 5
    elif log_total > 1000: score -= 3

    score = max(0, min(100, score))
    if score >= 80:
        return {"score": score, "label": "Excellent", "color": "#00e5a0"}
    elif score >= 60:
        return {"score": score, "label": "Good", "color": "#4d9fff"}
    elif score >= 40:
        return {"score": score, "label": "Fair", "color": "#ffb84d"}
    else:
        return {"score": score, "label": "Critical", "color": "#ff4d6a"}


def generate_report(data, cleanup_mode=False, server_port=None, token=None):
    """Generate HTML report from scan data and template."""
    home = Path.home()

    template_path = SCRIPT_DIR / "templates" / "report.html"
    html = template_path.read_text()

    # Inject data
    data_json = json.dumps(data, ensure_ascii=True)
    html = html.replace("/*{{DATA}}*/null", data_json)
    html = html.replace('/*{{HOME}}*/""', f'"{home}"')

    # Inject cleanup mode config
    cleanup_config = json.dumps({
        "enabled": cleanup_mode,
        "port": server_port,
        "token": token,
    })
    html = html.replace("/*{{CLEANUP}}*/null", cleanup_config)

    output = home / "Desktop" / "DiskReport.html"
    output.write_text(html)
    return output


def main():
    parser = argparse.ArgumentParser(description="Mac Disk Health Scanner")
    parser.add_argument("--json", action="store_true", help="Output scan data as JSON")
    parser.add_argument("--cleanup", action="store_true", help="Open report with live cleanup server")
    parser.add_argument("--clean", action="store_true", help="Interactive terminal cleanup")
    args = parser.parse_args()

    print("Scanning...", file=sys.stderr)
    from scanners import scan_all
    data = scan_all()
    data["health"] = compute_health(data)

    if args.json:
        print(json.dumps(data, indent=2, default=str))
        return

    if args.clean:
        try:
            from cli_clean import interactive_cleanup
            interactive_cleanup(data)
        except ImportError:
            print("Error: cli_clean.py not yet implemented.", file=sys.stderr)
            sys.exit(1)
        return

    if args.cleanup:
        try:
            from server import start_cleanup_server
            port, token = start_cleanup_server(data)
            data["cleanupMode"] = True
            output = generate_report(data, cleanup_mode=True, server_port=port, token=token)
            print(f"Report saved to: {output}")
            print(f"Cleanup server running on http://127.0.0.1:{port}")
            webbrowser.open(f"file://{output}")
            # Keep server running — it auto-shuts down after 10min idle
            try:
                import time
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\nServer stopped.")
        except ImportError:
            print("Error: server.py not yet implemented.", file=sys.stderr)
            sys.exit(1)
        return

    # Default: generate report and open
    data["cleanupMode"] = False
    output = generate_report(data)
    print(f"Report saved to: {output}")
    webbrowser.open(f"file://{output}")


if __name__ == "__main__":
    main()
