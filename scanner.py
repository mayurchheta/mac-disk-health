#!/usr/bin/env python3
import os, json, subprocess, webbrowser
from datetime import datetime
from pathlib import Path

home = Path.home()
output = home / "Desktop" / "DiskReport.html"

def run(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip()
    except:
        return ""

def get_size_mb(path):
    try:
        r = subprocess.run(["du", "-sm", str(path)], capture_output=True, text=True, timeout=15)
        return int(r.stdout.split()[0])
    except:
        return 0

def get_size_h(mb):
    if mb >= 1024:
        return f"{mb/1024:.1f} GB"
    return f"{mb} MB"

# Disk info
df_out = run("df -h /").split("\n")[1].split()
disk = {"total": df_out[1], "used": df_out[2], "avail": df_out[3], "pct": int(df_out[4].replace("%",""))}

# RAM info
phys = run("sysctl -n hw.memsize")
total_ram_mb = int(phys) // (1024*1024) if phys else 8192
vm_lines = run("vm_stat").split("\n")
page_size = 16384
vm = {}
for line in vm_lines:
    if ":" in line:
        parts = line.split(":")
        key = parts[0].strip().lower()
        val = parts[1].strip().rstrip(".")
        try: vm[key] = int(val)
        except: pass

free_pages = vm.get("pages free", 0)
active_pages = vm.get("pages active", 0)
inactive_pages = vm.get("pages inactive", 0)
speculative = vm.get("pages speculative", 0)
wired = vm.get("pages wired down", 0)
compressed = vm.get("pages occupied by compressor", 0)
purgeable = vm.get("pages purgeable", 0)

free_mb = (free_pages * page_size) // (1024*1024)
active_mb = (active_pages * page_size) // (1024*1024)
inactive_mb = (inactive_pages * page_size) // (1024*1024)
wired_mb = (wired * page_size) // (1024*1024)
compressed_mb = (compressed * page_size) // (1024*1024)
used_mb = total_ram_mb - free_mb

# Memory pressure
mp = run("memory_pressure")
pressure_pct = 50
for line in mp.split("\n"):
    if "free percentage" in line:
        try: pressure_pct = int(line.split(":")[1].strip().replace("%",""))
        except: pass

# Swap
swap_line = run("sysctl vm.swapusage")
swap_used = "0M"
swap_total = "0M"
if swap_line:
    parts = swap_line.split()
    for i,p in enumerate(parts):
        if p == "total":
            swap_total = parts[i+2] if i+2 < len(parts) else "0M"
        if p == "used":
            swap_used = parts[i+2] if i+2 < len(parts) else "0M"

ram = {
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

# Folders
folders = {}
for name, path in [("Downloads", home/"Downloads"), ("Caches", home/"Library"/"Caches"),
                     ("Documents", home/"Documents"), ("Desktop", home/"Desktop"),
                     ("Logs", home/"Library"/"Logs")]:
    folders[name] = get_size_mb(path)

# Caches
cache_dir = home / "Library" / "Caches"
caches = []
if cache_dir.is_dir():
    for d in sorted(cache_dir.iterdir()):
        if d.is_dir():
            mb = get_size_mb(d)
            if mb > 5:
                caches.append({"name": d.name, "mb": mb})
caches.sort(key=lambda x: x["mb"], reverse=True)
caches = caches[:20]

# Download subfolders
dl_dir = home / "Downloads"
dl_folders = []
if dl_dir.is_dir():
    for d in sorted(dl_dir.iterdir()):
        if d.is_dir() and not d.name.startswith("."):
            mb = get_size_mb(d)
            if mb > 10:
                dl_folders.append({"name": d.name, "mb": mb})
dl_folders.sort(key=lambda x: x["mb"], reverse=True)
dl_folders = dl_folders[:25]

# Downloads by file type
dl_by_type = {"Videos": 0, "Images": 0, "Documents": 0, "Archives": 0, "Code Projects": 0, "Audio": 0, "Other": 0}
video_ext = {".mp4",".mov",".avi",".mkv",".webm",".m4v"}
image_ext = {".jpg",".jpeg",".png",".gif",".webp",".heic",".svg",".psd",".avif",".tiff"}
doc_ext = {".pdf",".doc",".docx",".xls",".xlsx",".ppt",".pptx",".txt",".csv",".md"}
archive_ext = {".zip",".rar",".7z",".tar",".gz",".dmg"}
audio_ext = {".mp3",".wav",".m4a",".aac",".mpeg",".ogg"}
code_markers = {"package.json","Cargo.toml","go.mod","requirements.txt","pubspec.yaml"}

if dl_dir.is_dir():
    for item in dl_dir.iterdir():
        if item.is_file():
            ext = item.suffix.lower()
            try:
                sz = item.stat().st_size // (1024*1024)
            except:
                sz = 0
            if ext in video_ext: dl_by_type["Videos"] += sz
            elif ext in image_ext: dl_by_type["Images"] += sz
            elif ext in doc_ext: dl_by_type["Documents"] += sz
            elif ext in archive_ext: dl_by_type["Archives"] += sz
            elif ext in audio_ext: dl_by_type["Audio"] += sz
            else: dl_by_type["Other"] += sz
        elif item.is_dir() and not item.name.startswith("."):
            try:
                is_code = any((item / m).exists() for m in code_markers)
            except (PermissionError, OSError):
                is_code = False
            if is_code:
                dl_by_type["Code Projects"] += get_size_mb(item)
            # else counted in folder view

# Large files
large_files = []
if dl_dir.is_dir():
    for f in dl_dir.iterdir():
        if f.is_file():
            try:
                sz = f.stat().st_size
            except:
                continue
            if sz > 5*1024*1024:
                mb = round(sz/(1024*1024), 1)
                large_files.append({"name": f.name, "mb": mb})
large_files.sort(key=lambda x: x["mb"], reverse=True)
large_files = large_files[:20]

# App data
app_paths = [
    ("Google Chrome", home/"Library"/"Application Support"/"Google"/"Chrome"),
    ("VS Code", home/"Library"/"Application Support"/"Code"),
    ("Brave Browser", home/"Library"/"Application Support"/"BraveSoftware"),
    ("Firefox", home/"Library"/"Application Support"/"Firefox"),
    ("npm Cache", home/".npm"),
    ("Logs", home/"Library"/"Logs"),
]
app_data = []
for name, path in app_paths:
    mb = get_size_mb(path)
    if mb > 5:
        app_data.append({"name": name, "mb": mb})
app_data.sort(key=lambda x: x["mb"], reverse=True)

# Node modules
node_mods = []
result = run(f"find {dl_dir} -maxdepth 3 -name node_modules -type d -prune 2>/dev/null", timeout=30)
for line in result.split("\n"):
    if line.strip():
        mb = get_size_mb(line.strip())
        name = str(Path(line.strip()).parent.name)
        node_mods.append({"name": name, "path": line.strip(), "mb": mb})
node_mods.sort(key=lambda x: x["mb"], reverse=True)

# Explorer - scan major directories
def scan_dir(path, max_items=30):
    items = []
    if not path.is_dir():
        return items
    for entry in path.iterdir():
        if entry.name.startswith("."):
            continue
        try:
            if entry.is_file():
                sz = entry.stat().st_size // (1024*1024)
                items.append({"name": entry.name, "mb": sz, "type": "file", "path": str(entry)})
            elif entry.is_dir():
                mb = get_size_mb(entry)
                items.append({"name": entry.name, "mb": mb, "type": "folder", "path": str(entry)})
        except (PermissionError, OSError):
            continue
    items.sort(key=lambda x: x["mb"], reverse=True)
    return items[:max_items]

explorer_dirs = {}
for name, path in [("Desktop", home/"Desktop"), ("Documents", home/"Documents"),
                     ("Downloads", home/"Downloads"), ("Movies", home/"Movies"),
                     ("Music", home/"Music"), ("Pictures", home/"Pictures")]:
    explorer_dirs[name] = {"path": str(path), "mb": get_size_mb(path), "items": scan_dir(path)}

# Health score
score = 100
if disk["pct"] > 90: score -= 40
elif disk["pct"] > 80: score -= 25
elif disk["pct"] > 70: score -= 15
elif disk["pct"] > 60: score -= 5

if pressure_pct < 20: score -= 30
elif pressure_pct < 40: score -= 20
elif pressure_pct < 60: score -= 10

if compressed_mb > 3000: score -= 15
elif compressed_mb > 2000: score -= 10
elif compressed_mb > 1000: score -= 5

cache_total = sum(c["mb"] for c in caches)
if cache_total > 10000: score -= 10
elif cache_total > 5000: score -= 5

nm_total = sum(n["mb"] for n in node_mods)
if nm_total > 5000: score -= 5

score = max(0, min(100, score))
if score >= 80: health_label, health_color = "Excellent", "#00e5a0"
elif score >= 60: health_label, health_color = "Good", "#4d9fff"
elif score >= 40: health_label, health_color = "Fair", "#ffb84d"
else: health_label, health_color = "Critical", "#ff4d6a"

scan_date = datetime.now().strftime("%B %d, %Y at %I:%M %p")

data = {
    "scanDate": scan_date,
    "disk": disk,
    "ram": ram,
    "folders": folders,
    "caches": caches,
    "largeFiles": large_files,
    "dlFolders": dl_folders,
    "dlByType": dl_by_type,
    "appData": app_data,
    "nodeMods": node_mods,
    "health": {"score": score, "label": health_label, "color": health_color},
    "explorer": explorer_dirs,
}

data_json = json.dumps(data, ensure_ascii=True)

html = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<meta http-equiv="Pragma" content="no-cache">
<title>Disk Health Report v2</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,500;0,9..40,700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
  :root{--bg:#0a0a0f;--surface:#12121a;--surface2:#1a1a26;--border:#2a2a3a;--text:#e8e8f0;--text-dim:#8888a0;--accent:#00e5a0;--accent-dim:rgba(0,229,160,0.1);--danger:#ff4d6a;--danger-dim:rgba(255,77,106,0.1);--warn:#ffb84d;--warn-dim:rgba(255,184,77,0.1);--blue:#4d9fff;--blue-dim:rgba(77,159,255,0.1);--purple:#a855f7;--purple-dim:rgba(168,85,247,0.1)}
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:'DM Sans',sans-serif;background:var(--bg);color:var(--text);min-height:100vh}
  .noise{position:fixed;top:0;left:0;right:0;bottom:0;background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.03'/%3E%3C/svg%3E");pointer-events:none;z-index:0}
  .glow-orb{position:fixed;width:600px;height:600px;border-radius:50%;filter:blur(120px);opacity:0.07;pointer-events:none;z-index:0}
  .glow-orb.green{background:var(--accent);top:-200px;left:-100px}
  .glow-orb.pink{background:var(--danger);bottom:-200px;right:-100px}
  .container{position:relative;z-index:1;max-width:1200px;margin:0 auto;padding:40px 24px}
  header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:48px;flex-wrap:wrap;gap:16px}
  h1{font-size:32px;font-weight:700;letter-spacing:-0.5px;background:linear-gradient(135deg,var(--text),var(--accent));-webkit-background-clip:text;-webkit-text-fill-color:transparent}
  .scan-date{font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--text-dim);padding:8px 16px;border:1px solid var(--border);border-radius:8px;background:var(--surface)}
  .tabs{display:flex;gap:4px;margin-bottom:32px;background:var(--surface);padding:4px;border-radius:12px;border:1px solid var(--border);overflow-x:auto}
  .tab{padding:10px 20px;border-radius:8px;border:none;background:transparent;color:var(--text-dim);font-family:'DM Sans',sans-serif;font-size:14px;font-weight:500;cursor:pointer;transition:all .2s;white-space:nowrap}
  .tab:hover{color:var(--text);background:var(--surface2)}
  .tab.active{color:var(--bg);background:var(--accent)}
  .tab-content{display:none;animation:fadeIn .3s ease}
  .tab-content.active{display:block}
  @keyframes fadeIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
  @keyframes countUp{from{opacity:0;transform:scale(0.8)}to{opacity:1;transform:scale(1)}}

  /* Health Score */
  .health-banner{display:flex;align-items:center;gap:32px;background:var(--surface);border:1px solid var(--border);border-radius:20px;padding:32px;margin-bottom:32px}
  .health-ring{position:relative;width:120px;height:120px;flex-shrink:0}
  .health-ring svg{transform:rotate(-90deg)}
  .health-ring-bg{fill:none;stroke:var(--surface2);stroke-width:8}
  .health-ring-fill{fill:none;stroke-width:8;stroke-linecap:round;transition:stroke-dashoffset 1.5s ease}
  .health-score-num{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-family:'JetBrains Mono',monospace;font-size:32px;font-weight:700}
  .health-info h2{font-size:22px;margin-bottom:6px}
  .health-info p{color:var(--text-dim);font-size:14px;line-height:1.6}

  .overview-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-bottom:32px}
  .stat-card{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:24px;transition:transform .2s,border-color .2s}
  .stat-card:hover{transform:translateY(-2px);border-color:var(--accent)}
  .stat-label{font-size:11px;font-weight:500;color:var(--text-dim);text-transform:uppercase;letter-spacing:1px;margin-bottom:8px}
  .stat-value{font-family:'JetBrains Mono',monospace;font-size:26px;font-weight:600}
  .green{color:var(--accent)}.red{color:var(--danger)}.yellow{color:var(--warn)}.blue{color:var(--blue)}.purple{color:var(--purple)}

  /* Gauge */
  .disk-gauge{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:28px;margin-bottom:24px}
  .gauge-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px}
  .gauge-title{font-size:16px;font-weight:700}
  .gauge-bar-bg{height:20px;background:var(--surface2);border-radius:10px;overflow:hidden}
  .gauge-bar-fill{height:100%;border-radius:10px;transition:width 1s ease;position:relative;overflow:hidden}
  .gauge-bar-fill::after{content:'';position:absolute;top:0;left:0;right:0;bottom:0;background:linear-gradient(90deg,transparent 0%,rgba(255,255,255,0.1) 50%,transparent 100%);animation:shimmer 2s infinite}
  @keyframes shimmer{0%{transform:translateX(-100%)}100%{transform:translateX(100%)}}
  .gauge-labels{display:flex;justify-content:space-between;margin-top:10px;font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--text-dim)}

  /* RAM bars */
  .ram-breakdown{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-bottom:24px}
  .ram-item{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:18px}
  .ram-item-header{display:flex;justify-content:space-between;margin-bottom:10px}
  .ram-item-label{font-size:13px;color:var(--text-dim)}
  .ram-item-value{font-family:'JetBrains Mono',monospace;font-size:13px;font-weight:600}
  .ram-bar-bg{height:8px;background:var(--surface2);border-radius:4px;overflow:hidden}
  .ram-bar{height:100%;border-radius:4px;transition:width 1s ease}

  /* Tables */
  .data-section{background:var(--surface);border:1px solid var(--border);border-radius:16px;overflow:hidden;margin-bottom:24px}
  .section-header{padding:18px 24px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
  .section-title{font-size:16px;font-weight:700}
  .section-badge{font-family:'JetBrains Mono',monospace;font-size:12px;padding:4px 12px;border-radius:20px;background:var(--accent-dim);color:var(--accent)}
  .sort-btn{background:var(--surface2);border:1px solid var(--border);color:var(--text-dim);font-family:'DM Sans',sans-serif;font-size:12px;padding:4px 12px;border-radius:6px;cursor:pointer;transition:all .2s}
  .sort-btn:hover{color:var(--text);border-color:var(--accent)}
  .sort-btn.active{color:var(--accent);border-color:var(--accent)}
  .data-row{display:flex;justify-content:space-between;align-items:center;padding:12px 24px;border-bottom:1px solid var(--border);transition:background .15s}
  .data-row:last-child{border-bottom:none}
  .data-row:hover{background:var(--surface2)}
  .data-row .name{font-size:14px;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding-right:12px}
  .data-row .size{font-family:'JetBrains Mono',monospace;font-size:13px;font-weight:600;white-space:nowrap}
  .size-bar-container{width:100px;height:6px;background:var(--surface2);border-radius:3px;margin-left:12px;overflow:hidden;flex-shrink:0}
  .size-bar{height:100%;border-radius:3px;transition:width .6s ease}
  .copy-btn{margin-left:12px;background:var(--surface2);border:1px solid var(--border);color:var(--text-dim);font-size:11px;padding:3px 10px;border-radius:6px;cursor:pointer;transition:all .2s;white-space:nowrap;font-family:'JetBrains Mono',monospace}
  .copy-btn:hover{color:var(--accent);border-color:var(--accent)}
  .copy-btn.copied{color:var(--accent);border-color:var(--accent)}
  .size.lg{color:var(--danger)}.size.md{color:var(--warn)}.size.sm{color:var(--accent)}

  /* Donut */
  .donut-container{display:flex;align-items:center;gap:32px;flex-wrap:wrap;justify-content:center;margin-bottom:24px;background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:28px}
  .donut-chart{position:relative;width:180px;height:180px;flex-shrink:0}
  .donut-chart svg{transform:rotate(-90deg)}
  .donut-center{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);text-align:center}
  .donut-center .val{font-family:'JetBrains Mono',monospace;font-size:20px;font-weight:700}
  .donut-center .lbl{font-size:11px;color:var(--text-dim)}
  .donut-legend{display:flex;flex-direction:column;gap:10px}
  .legend-item{display:flex;align-items:center;gap:10px;font-size:13px}
  .legend-dot{width:10px;height:10px;border-radius:3px;flex-shrink:0}
  .legend-value{font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--text-dim);margin-left:auto;padding-left:16px}

  /* Explorer */
  .explorer-folders{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:24px}
  .folder-card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:20px;cursor:pointer;transition:all .2s}
  .folder-card:hover{border-color:var(--accent);transform:translateY(-2px)}
  .folder-card.active{border-color:var(--accent);background:var(--surface2)}
  .folder-card .fc-icon{font-size:24px;margin-bottom:8px}
  .folder-card .fc-name{font-size:14px;font-weight:600;margin-bottom:4px}
  .folder-card .fc-size{font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--text-dim)}
  .open-btn{margin-left:8px;background:var(--blue-dim);border:1px solid var(--blue);color:var(--blue);font-size:11px;padding:3px 10px;border-radius:6px;cursor:pointer;transition:all .2s;white-space:nowrap;font-family:'JetBrains Mono',monospace;text-decoration:none}
  .open-btn:hover{background:var(--blue);color:var(--bg)}
  .type-icon{margin-right:6px;opacity:0.5}
  .action-hint{margin-top:12px;padding:14px 24px;background:var(--surface2);border-radius:12px;font-size:13px;color:var(--text-dim);border-left:3px solid var(--accent)}
  .action-hint code{font-family:'JetBrains Mono',monospace;background:var(--bg);padding:2px 8px;border-radius:4px;font-size:12px;color:var(--accent)}
  footer{margin-top:48px;text-align:center;font-size:12px;color:var(--text-dim);opacity:0.5}
  @media(max-width:640px){.container{padding:20px 16px}h1{font-size:24px}.stat-value{font-size:20px}.size-bar-container,.copy-btn{display:none}.health-banner{flex-direction:column;text-align:center}}
</style>
</head>
<body>
<div class="noise"></div>
<div class="glow-orb green"></div>
<div class="glow-orb pink"></div>
<div class="container">
  <header>
    <div>
      <h1>Disk Health Report</h1>
      <p style="color:var(--text-dim);margin-top:4px;font-size:14px">System storage &amp; memory analysis</p>
    </div>
    <div class="scan-date" id="scanDate"></div>
  </header>

  <div class="tabs" id="tabBar"></div>

  <div class="tab-content active" id="tab-overview"></div>
  <div class="tab-content" id="tab-memory"></div>
  <div class="tab-content" id="tab-caches"></div>
  <div class="tab-content" id="tab-downloads"></div>
  <div class="tab-content" id="tab-large-files"></div>
  <div class="tab-content" id="tab-app-data"></div>
  <div class="tab-content" id="tab-explorer"></div>

  <footer>Disk Health Report v2 &middot; Rescan: <code style="font-family:'JetBrains Mono',monospace">bash ~/Desktop/disk-scanner.sh</code></footer>
</div>

<script>
const D = ''' + data_json + ''';

try {
// Helpers
function fmb(mb){return mb>=1024?(mb/1024).toFixed(1)+' GB':mb+' MB'}
function sc(mb){return mb>=1024?'lg':mb>=256?'md':'sm'}
function scolor(mb){return mb>=1024?'var(--danger)':mb>=256?'var(--warn)':'var(--accent)'}

function copyCmd(btn,path){
  navigator.clipboard.writeText('rm -rf "'+path+'"');
  btn.textContent='copied!';btn.classList.add('copied');
  setTimeout(()=>{btn.textContent='copy rm';btn.classList.remove('copied')},1500);
}
function openFolder(path){
  navigator.clipboard.writeText('open "'+path+'"');
  // Try file:// link as fallback
  window.open('file://'+encodeURI(path));
}
function copyOpen(btn,path){
  var p=path.replace(/&quot;/g,'');
  navigator.clipboard.writeText('open "'+p+'"');
  // Also try to open via file:// link
  try{window.open('file://'+encodeURI(p))}catch(e){}
  btn.textContent='copied!';btn.classList.add('copied');
  setTimeout(function(){btn.textContent='open';btn.classList.remove('copied')},1500);
}
function fileIcon(name,type){
  if(type==='folder') return '<span class="type-icon">&#128193;</span>';
  const ext=name.split('.').pop().toLowerCase();
  if(['mp4','mov','avi','mkv','webm'].includes(ext)) return '<span class="type-icon">&#127909;</span>';
  if(['jpg','jpeg','png','gif','webp','heic','svg','psd'].includes(ext)) return '<span class="type-icon">&#128247;</span>';
  if(['pdf','doc','docx','xls','xlsx','txt','csv','md'].includes(ext)) return '<span class="type-icon">&#128196;</span>';
  if(['zip','rar','7z','tar','gz','dmg'].includes(ext)) return '<span class="type-icon">&#128230;</span>';
  if(['mp3','wav','m4a','aac'].includes(ext)) return '<span class="type-icon">&#127925;</span>';
  return '<span class="type-icon">&#128196;</span>';
}

// Tabs
const tabs=[["overview","Overview"],["memory","Memory"],["explorer","Explorer"],["caches","Caches"],["downloads","Downloads"],["large-files","Large Files"],["app-data","App Data"]];
document.getElementById("tabBar").innerHTML=tabs.map(([id,label],i)=>
  `<button class="tab${i===0?' active':''}" onclick="showTab(this,'${id}')">${label}</button>`
).join("");

function showTab(btn,name){
  document.querySelectorAll('.tab-content').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.getElementById('tab-'+name).classList.add('active');
  btn.classList.add('active');
}

// Scan date
document.getElementById("scanDate").textContent=D.scanDate;

// ===== OVERVIEW =====
const h=D.health;
const circumference=2*Math.PI*48;
const dashoffset=circumference-(h.score/100)*circumference;

let overviewHTML=`
<div class="health-banner">
  <div class="health-ring">
    <svg width="120" height="120" viewBox="0 0 120 120">
      <circle class="health-ring-bg" cx="60" cy="60" r="48"/>
      <circle class="health-ring-fill" cx="60" cy="60" r="48"
        stroke="${h.color}" stroke-dasharray="${circumference}" stroke-dashoffset="${dashoffset}"/>
    </svg>
    <div class="health-score-num" style="color:${h.color}">${h.score}</div>
  </div>
  <div class="health-info">
    <h2 style="color:${h.color}">System Health: ${h.label}</h2>
    <p>Disk ${D.disk.pct}% used (${D.disk.avail} free) &middot; Memory pressure ${D.ram.pressure_free}% free &middot; Compressor ${fmb(D.ram.compressed)}</p>
  </div>
</div>`;

// Disk gauge
let barColor='linear-gradient(90deg,#00e5a0,#00c9e5)';
if(D.disk.pct>80)barColor='linear-gradient(90deg,#ff4d6a,#ff8a4d)';
else if(D.disk.pct>60)barColor='linear-gradient(90deg,#ffb84d,#ff8a4d)';

overviewHTML+=`
<div class="disk-gauge">
  <div class="gauge-header">
    <span class="gauge-title">Disk Usage</span>
    <span style="font-family:'JetBrains Mono',monospace;font-size:14px;color:${D.disk.pct>80?'var(--danger)':D.disk.pct>60?'var(--warn)':'var(--accent)'}">${D.disk.pct}% used</span>
  </div>
  <div class="gauge-bar-bg">
    <div class="gauge-bar-fill" id="gaugeBar" style="width:0%;background:${barColor}"></div>
  </div>
  <div class="gauge-labels">
    <span>Used: ${D.disk.used}</span>
    <span>Free: ${D.disk.avail}</span>
    <span>Total: ${D.disk.total}</span>
  </div>
</div>`;

// Overview cards
const cards=[
  {l:"Downloads",v:fmb(D.folders.Downloads),c:D.folders.Downloads>5000?"red":"green"},
  {l:"Caches",v:fmb(D.folders.Caches),c:D.folders.Caches>3000?"yellow":"green"},
  {l:"RAM Used",v:fmb(D.ram.used)+" / "+fmb(D.ram.total),c:D.ram.pressure_free<30?"red":D.ram.pressure_free<60?"yellow":"green"},
  {l:"Memory Pressure",v:D.ram.pressure_free+"% free",c:D.ram.pressure_free<30?"red":D.ram.pressure_free<60?"yellow":"green"},
  {l:"Compressor",v:fmb(D.ram.compressed),c:D.ram.compressed>2000?"red":D.ram.compressed>1000?"yellow":"green"},
  {l:"Documents",v:fmb(D.folders.Documents),c:"blue"},
];
overviewHTML+='<div class="overview-grid">'+cards.map(c=>`
  <div class="stat-card"><div class="stat-label">${c.l}</div><div class="stat-value ${c.c}">${c.v}</div></div>`).join('')+'</div>';

overviewHTML+=`<div class="action-hint">&#128161; Run <code>bash ~/Desktop/disk-scanner.sh</code> anytime to regenerate this report.</div>`;
document.getElementById("tab-overview").innerHTML=overviewHTML;
setTimeout(()=>{document.getElementById("gaugeBar").style.width=D.disk.pct+"%"},200);

// ===== MEMORY =====
let memHTML=`
<div class="disk-gauge">
  <div class="gauge-header">
    <span class="gauge-title">RAM Usage</span>
    <span style="font-family:'JetBrains Mono',monospace;font-size:14px;color:${D.ram.pressure_free<30?'var(--danger)':D.ram.pressure_free<60?'var(--warn)':'var(--accent)'}">Pressure: ${D.ram.pressure_free}% free</span>
  </div>
  <div class="gauge-bar-bg">
    <div class="gauge-bar-fill" id="ramBar" style="width:0%;background:${D.ram.pressure_free<30?'linear-gradient(90deg,#ff4d6a,#ff8a4d)':D.ram.pressure_free<60?'linear-gradient(90deg,#ffb84d,#ff8a4d)':'linear-gradient(90deg,#00e5a0,#00c9e5)'}"></div>
  </div>
  <div class="gauge-labels">
    <span>Used: ${fmb(D.ram.used)}</span>
    <span>Free: ${fmb(D.ram.free)}</span>
    <span>Total: ${fmb(D.ram.total)}</span>
  </div>
</div>`;

const ramItems=[
  {l:"Active",v:D.ram.active,c:"var(--danger)",d:"Memory currently in use by apps"},
  {l:"Wired",v:D.ram.wired,c:"var(--warn)",d:"Memory locked by the OS kernel"},
  {l:"Compressed",v:D.ram.compressed,c:"var(--purple)",d:"Memory compressed to save space"},
  {l:"Inactive",v:D.ram.inactive,c:"var(--blue)",d:"Recently used, can be reclaimed"},
  {l:"Free",v:D.ram.free,c:"var(--accent)",d:"Immediately available"},
];
memHTML+='<div class="ram-breakdown">'+ramItems.map(r=>{
  const pct=Math.min(100,Math.round(r.v/D.ram.total*100));
  return `<div class="ram-item">
    <div class="ram-item-header">
      <span class="ram-item-label">${r.l} <span style="font-size:11px;color:var(--text-dim)">&mdash; ${r.d}</span></span>
      <span class="ram-item-value" style="color:${r.c}">${fmb(r.v)}</span>
    </div>
    <div class="ram-bar-bg"><div class="ram-bar" style="width:${pct}%;background:${r.c}"></div></div>
  </div>`;
}).join('')+'</div>';

memHTML+=`<div class="overview-grid">
  <div class="stat-card"><div class="stat-label">Swap Used</div><div class="stat-value blue">${D.ram.swap_used}</div></div>
  <div class="stat-card"><div class="stat-label">Swap Total</div><div class="stat-value blue">${D.ram.swap_total}</div></div>
</div>`;

memHTML+=`<div class="action-hint">&#128161; macOS aggressively uses all available RAM for caching. <strong>Memory pressure</strong> (not free RAM) is the real health indicator. Above 50% free = healthy.</div>`;
document.getElementById("tab-memory").innerHTML=memHTML;
setTimeout(()=>{const pct=Math.round(D.ram.used/D.ram.total*100);document.getElementById("ramBar").style.width=pct+"%"},400);

// ===== CACHES =====
const cacheMax=D.caches.length?D.caches[0].mb:1;
const cacheTotal=D.caches.reduce((a,c)=>a+c.mb,0);
let cacheHTML=`<div class="data-section">
  <div class="section-header">
    <span class="section-title">Cache Directories</span>
    <div style="display:flex;gap:8px;align-items:center">
      <span class="section-badge">${fmb(cacheTotal)} total</span>
      <button class="sort-btn active" onclick="sortList('cacheList',D.caches,'size',this)">Size &#9660;</button>
      <button class="sort-btn" onclick="sortList('cacheList',D.caches,'name',this)">Name</button>
    </div>
  </div>
  <div id="cacheList"></div>
</div>`;
cacheHTML+=`<div class="action-hint">&#128161; Caches are safe to delete. Click <strong>copy rm</strong> to copy the delete command to clipboard.</div>`;
document.getElementById("tab-caches").innerHTML=cacheHTML;

function renderCaches(items){
  const mx=items.length?Math.max(...items.map(i=>i.mb)):1;
  document.getElementById("cacheList").innerHTML=items.map(c=>`
    <div class="data-row">
      <span class="name">${c.name}</span>
      <span class="size ${sc(c.mb)}">${fmb(c.mb)}</span>
      <div class="size-bar-container"><div class="size-bar" style="width:${c.mb/mx*100}%;background:${scolor(c.mb)}"></div></div>
      <button class="copy-btn" onclick="copyCmd(this,'${HOME}/Library/Caches/${c.name}')">copy rm</button>
    </div>`).join('');
}
const HOME="''' + str(home) + '''";
renderCaches(D.caches);

// ===== DOWNLOADS =====
// Donut by type
const typeColors={"Videos":"#ff4d6a","Images":"#4d9fff","Documents":"#ffb84d","Archives":"#a855f7","Code Projects":"#00e5a0","Audio":"#ff8a4d","Other":"#666"};
const types=Object.entries(D.dlByType).filter(([k,v])=>v>0).sort((a,b)=>b[1]-a[1]);
const typeTotal=types.reduce((a,[k,v])=>a+v,0)||1;

let donutSegments="", offset=0;
const donutR=70, donutCirc=2*Math.PI*donutR;
types.forEach(([name,mb])=>{
  const pct=mb/typeTotal;
  const dash=pct*donutCirc;
  const gap=donutCirc-dash;
  donutSegments+=`<circle cx="90" cy="90" r="${donutR}" fill="none" stroke="${typeColors[name]||'#666'}" stroke-width="16" stroke-dasharray="${dash} ${gap}" stroke-dashoffset="${-offset}" opacity="0.85"/>`;
  offset+=dash;
});

let dlHTML=`<div class="donut-container">
  <div class="donut-chart">
    <svg width="180" height="180" viewBox="0 0 180 180">
      <circle cx="90" cy="90" r="${donutR}" fill="none" stroke="var(--surface2)" stroke-width="16"/>
      ${donutSegments}
    </svg>
    <div class="donut-center"><div class="val">${fmb(typeTotal)}</div><div class="lbl">by type</div></div>
  </div>
  <div class="donut-legend">
    ${types.map(([name,mb])=>`<div class="legend-item"><div class="legend-dot" style="background:${typeColors[name]||'#666'}"></div>${name}<span class="legend-value">${fmb(mb)}</span></div>`).join('')}
  </div>
</div>`;

const dlMax=D.dlFolders.length?D.dlFolders[0].mb:1;
dlHTML+=`<div class="data-section">
  <div class="section-header">
    <span class="section-title">Subfolders</span>
    <div style="display:flex;gap:8px;align-items:center">
      <span class="section-badge">${D.dlFolders.length} folders</span>
      <button class="sort-btn active" onclick="sortList('dlList',D.dlFolders,'size',this)">Size &#9660;</button>
      <button class="sort-btn" onclick="sortList('dlList',D.dlFolders,'name',this)">Name</button>
    </div>
  </div>
  <div id="dlList"></div>
</div>`;
document.getElementById("tab-downloads").innerHTML=dlHTML;

function renderDl(items){
  const mx=items.length?Math.max(...items.map(i=>i.mb)):1;
  document.getElementById("dlList").innerHTML=items.map(c=>`
    <div class="data-row">
      <span class="name">&#128193; ${c.name}</span>
      <span class="size ${sc(c.mb)}">${fmb(c.mb)}</span>
      <div class="size-bar-container"><div class="size-bar" style="width:${c.mb/mx*100}%;background:${scolor(c.mb)}"></div></div>
      <button class="open-btn" onclick="copyOpen(this,'${HOME}/Downloads/${c.name}')">open</button>
    </div>`).join('');
}
renderDl(D.dlFolders);

// ===== LARGE FILES =====
let lfHTML=`<div class="data-section">
  <div class="section-header">
    <span class="section-title">Large Files in Downloads (&gt;5MB)</span>
    <span class="section-badge">${D.largeFiles.length} files</span>
  </div>`;
if(D.largeFiles.length){
  const lfMax=D.largeFiles[0].mb;
  lfHTML+=D.largeFiles.map(f=>`
    <div class="data-row">
      <span class="name">${f.name}</span>
      <span class="size ${sc(f.mb)}">${fmb(f.mb)}</span>
      <div class="size-bar-container"><div class="size-bar" style="width:${f.mb/lfMax*100}%;background:${scolor(f.mb)}"></div></div>
    </div>`).join('');
}else{lfHTML+='<div style="padding:40px;text-align:center;color:var(--text-dim)">No large files found</div>';}
lfHTML+='</div>';
document.getElementById("tab-large-files").innerHTML=lfHTML;

// ===== APP DATA =====
const appMax=D.appData.length?D.appData[0].mb:1;
let appHTML=`<div class="data-section">
  <div class="section-header">
    <span class="section-title">Application Data</span>
    <span class="section-badge">${D.appData.length} apps</span>
  </div>
  ${D.appData.map(a=>`
    <div class="data-row">
      <span class="name">${a.name}</span>
      <span class="size ${sc(a.mb)}">${fmb(a.mb)}</span>
      <div class="size-bar-container"><div class="size-bar" style="width:${a.mb/appMax*100}%;background:${scolor(a.mb)}"></div></div>
    </div>`).join('')}
</div>`;

if(D.nodeMods.length){
  const nmTotal=D.nodeMods.reduce((a,n)=>a+n.mb,0);
  const nmMax=D.nodeMods[0].mb;
  appHTML+=`<div class="data-section">
    <div class="section-header">
      <span class="section-title">node_modules in Downloads</span>
      <span class="section-badge">${fmb(nmTotal)} total</span>
    </div>
    ${D.nodeMods.map(n=>`
      <div class="data-row">
        <span class="name">${n.name}</span>
        <span class="size ${sc(n.mb)}">${fmb(n.mb)}</span>
        <div class="size-bar-container"><div class="size-bar" style="width:${n.mb/nmMax*100}%;background:${scolor(n.mb)}"></div></div>
        <button class="copy-btn" onclick="copyCmd(this,'${n.path}')">copy rm</button>
      </div>`).join('')}
  </div>`;
}

appHTML+=`<div class="action-hint">&#9888; App data contains settings and profiles. Only delete if the app is uninstalled.</div>`;
document.getElementById("tab-app-data").innerHTML=appHTML;

// ===== EXPLORER =====
const folderIcons={"Desktop":"&#128421;","Documents":"&#128196;","Downloads":"&#11015;","Movies":"&#127909;","Music":"&#127925;","Pictures":"&#128247;"};
const expDirs=Object.entries(D.explorer).filter(([k,v])=>v.mb>0);
let expHTML='<div class="explorer-folders" id="expFolders">';
expHTML+=expDirs.map(([name,d],i)=>`
  <div class="folder-card${i===0?' active':''}" onclick="showExplorerDir('${name}',this)">
    <div class="fc-icon">${folderIcons[name]||'&#128193;'}</div>
    <div class="fc-name">${name}</div>
    <div class="fc-size">${fmb(d.mb)}</div>
  </div>`).join('');
expHTML+='</div>';
expHTML+='<div class="data-section"><div class="section-header"><span class="section-title" id="expTitle"></span><div style="display:flex;gap:8px;align-items:center"><span class="section-badge" id="expBadge"></span><button class="sort-btn active" id="expSortSize">Size &#9660;</button><button class="sort-btn" id="expSortName">Name</button></div></div><div id="expList"></div></div>';
expHTML+='<div class="action-hint">&#128161; Click <strong>open</strong> to copy the Finder open command. Paste in Terminal to open the folder.</div>';
document.getElementById("tab-explorer").innerHTML=expHTML;
document.getElementById("expSortSize").onclick=function(){sortExplorer("size",this)};
document.getElementById("expSortName").onclick=function(){sortExplorer("name",this)};

let currentExpDir=expDirs.length?expDirs[0][0]:'';
let currentExpSort='size';

function showExplorerDir(name,card){
  currentExpDir=name;
  document.querySelectorAll('.folder-card').forEach(c=>c.classList.remove('active'));
  if(card)card.classList.add('active');
  renderExplorer();
}

function sortExplorer(mode,btn){
  currentExpSort=mode;
  btn.parentElement.querySelectorAll('.sort-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  renderExplorer();
}

function renderExplorer(){
  const dir=D.explorer[currentExpDir];
  if(!dir)return;
  document.getElementById("expTitle").innerHTML=currentExpDir+' <button class="open-btn" onclick="copyOpen(this,&quot;'+dir.path+'&quot;)">open folder</button>';
  const items=[...dir.items];
  if(currentExpSort==='name')items.sort((a,b)=>a.name.localeCompare(b.name));
  else items.sort((a,b)=>b.mb-a.mb);
  document.getElementById("expBadge").textContent=items.length+' items - '+fmb(dir.mb)+' total';
  const mx=items.length?Math.max(...items.map(i=>i.mb),1):1;
  document.getElementById("expList").innerHTML=items.length?items.map(item=>`
    <div class="data-row">
      <span class="name">${fileIcon(item.name,item.type)}${item.name}</span>
      <span class="size ${sc(item.mb)}">${item.mb<1?'<1 MB':fmb(item.mb)}</span>
      <div class="size-bar-container"><div class="size-bar" style="width:${Math.max(1,item.mb/mx*100)}%;background:${scolor(item.mb)}"></div></div>
      ${item.type==='folder'?'<button class="open-btn" onclick="copyOpen(this,&quot;'+item.path+'&quot;)">open</button>':''}
    </div>`).join(''):'<div style="padding:40px;text-align:center;color:var(--text-dim)">Empty folder</div>';
}
if(currentExpDir)renderExplorer();

// Sort function
function sortList(containerId, data, mode, btn){
  const sorted=[...data];
  if(mode==='name')sorted.sort((a,b)=>a.name.localeCompare(b.name));
  else sorted.sort((a,b)=>b.mb-a.mb);
  btn.parentElement.querySelectorAll('.sort-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  if(containerId==='cacheList')renderCaches(sorted);
  else if(containerId==='dlList')renderDl(sorted);
}
} catch(err) {
  document.querySelector('.container').innerHTML='<div style="padding:40px;text-align:center"><h1 style="color:#ff4d6a;margin-bottom:16px">Report Error</h1><p style="color:#8888a0;margin-bottom:16px">Something went wrong rendering the report:</p><pre style="background:#12121a;padding:20px;border-radius:12px;color:#ffb84d;text-align:left;overflow-x:auto;font-size:13px">'+err.message+'\\n\\nLine: '+err.lineNumber+'\\nStack: '+err.stack+'</pre><p style="color:#8888a0;margin-top:16px">Try running <code style="color:#00e5a0">bash ~/Desktop/disk-scanner.sh</code> again.</p></div>';
}
</script>
</body>
</html>'''

with open(output, "w") as f:
    f.write(html)

print(f"✅ Report saved to: {output}")
import webbrowser
webbrowser.open(f"file://{output}")
