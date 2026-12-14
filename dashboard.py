"""Capture Linux host health and render a local HTML dashboard."""
import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import shutil
import sys
import time

PROC = Path("/proc")


def cpu_counters(text):
    row = text.splitlines()[0].split()
    if row[0] != "cpu" or len(row) < 5:
        raise ValueError("invalid /proc/stat")
    c = [int(x) for x in row[1:9]]
    return sum(c), c[3] + (c[4] if len(c) >= 5 else 0)


def cpu_percent(before, after):
    total, idle = (b - a for a, b in zip(before, after))
    if total <= 0 or not 0 <= idle <= total:
        raise ValueError("CPU counters reset or did not advance")
    return round(100 * (total - idle) / total, 2)


def memory_percent(text):
    relevant = {}
    for line in text.splitlines():
        name, _, value = line.partition(":")
        if name in {"MemTotal", "MemAvailable"}:
            tokens = value.split()
            if len(tokens) != 2 or tokens[1] != "kB":
                raise ValueError("invalid Linux memory counters")
            relevant[name] = int(tokens[0])
    total = relevant.get("MemTotal", 0)
    available = relevant.get("MemAvailable", -1)
    if total < 1 or not 0 <= available <= total:
        raise ValueError("missing or invalid Linux memory counters")
    return round(100 * (total - available) / total, 2)


def collect(path, seconds):
    before = cpu_counters((PROC / "stat").read_text())
    time.sleep(seconds)
    after = cpu_counters((PROC / "stat").read_text())
    fs = shutil.disk_usage(path)
    uptime = float((PROC / "uptime").read_text().split()[0])
    return {
        "sampled_utc": datetime.now(timezone.utc).isoformat(),
        "cpu_busy_percent": cpu_percent(before, after),
        "memory_used_percent": memory_percent((PROC / "meminfo").read_text()),
        "disk_used_percent": round(100 * fs.used / fs.total, 2),
        "uptime_seconds": int(uptime),
        "disk_path": str(path),
    }


def render(snapshot, threshold):
    items = (
        ("CPU busy", snapshot["cpu_busy_percent"]),
        ("RAM in use", snapshot["memory_used_percent"]),
        ("Filesystem in use", snapshot["disk_used_percent"]),
    )
    metrics = []
    for label, value in items:
        state = "Review" if value >= threshold else "Below threshold"
        metrics.append(f'<tr><th scope="row">{label}</th><td><meter min="0" max="100" '
                       f'value="{value}">{value}</meter> {value:.2f}%</td><td>{state}</td></tr>')
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Linux Host Health</title><style>body{font:17px system-ui;max-width:56rem;margin:2rem auto;'
        'padding:0 1rem;background:#f2f6fa;color:#183047}table{width:100%;border-collapse:collapse;background:#fff}'
        'td,th{padding:0.7rem;text-align:left;border-bottom:1px solid #a8b9c8}</style>'
        '<h1>Linux host health</h1>'
        f"<p>Sampled {escape(snapshot['sampled_utc'])}. Uptime: {snapshot['uptime_seconds']} seconds.</p>"
        f"<p>Filesystem path: {escape(snapshot['disk_path'])}. Review threshold: {threshold}%.</p>"
        '<table><thead><tr><th scope="col">Metric</th><th scope="col">Usage</th><th scope="col">Status</th></tr>'
        '<tbody>' + "".join(metrics) + '</tbody></table></html>\n'
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--path", type=Path, default=Path("/"), help="path on the filesystem to measure")
    p.add_argument("--sample-seconds", default=0.5, type=float)
    p.add_argument("--warn-percent", default=85, type=int)
    p.add_argument("--html", type=Path, help="new local output file, never overwritten")
    args = p.parse_args()
    try:
        if sys.platform != "linux":
            raise ValueError("this command requires Linux or WSL")
        if not .2 <= args.sample_seconds <= 5:
            raise ValueError("sample-seconds must be 0.2–5")
        if not 1 <= args.warn_percent <= 100:
            raise ValueError("warn-percent must be 1–100")
        result = collect(args.path, args.sample_seconds)
        result["over_threshold"] = [k for k, v in result.items() if k.endswith("_percent") and v >= args.warn_percent]
        if args.html:
            with args.html.open("x", encoding="utf-8") as f:
                f.write(render(result, args.warn_percent))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, IndexError, ArithmeticError) as exc:
        print(f"Cannot capture host health: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
