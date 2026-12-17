"""Run ONE fault scenario and save a CPU/health time series to a CSV file.

Examples:
  python run_fault.py persistent --duration 90                  (control: no action)
  python run_fault.py persistent --duration 90 --restart-at 40  (with a restart action)
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import psutil

BASE = Path(__file__).parent
URL = "http://127.0.0.1:9100"
RUNS_DIR = BASE / "runs"
RUNS_DIR.mkdir(exist_ok=True)
HEALTHY_MS = 200          # the app counts as healthy if /work answers faster than this


def call(path, payload=None, timeout=3):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(URL + path, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def start_app():
    proc = subprocess.Popen([sys.executable, str(BASE / "testapp.py")], cwd=BASE)
    for _ in range(50):
        try:
            call("/health")
            return proc
        except Exception:
            time.sleep(0.2)
    proc.kill()
    raise RuntimeError("TestApp did not start")


def kill_tree(proc):
    """Stop a process and all of its children."""
    try:
        root = psutil.Process(proc.pid)
        for child in root.children(recursive=True):
            child.kill()
        root.kill()
    except psutil.NoSuchProcess:
        pass


def tree_cpu(cache, pid):
    """CPU % of a process plus its children (100 = one full core)."""
    try:
        root = psutil.Process(pid)
        procs = [root] + root.children(recursive=True)
    except psutil.NoSuchProcess:
        return 0.0
    total = 0.0
    for p in procs:
        p = cache.setdefault(p.pid, p)       # reuse the object so readings are meaningful
        try:
            total += p.cpu_percent(interval=None)
        except psutil.NoSuchProcess:
            pass
    return round(total, 1)


def report_incident(kind, seed, row):
    """Send the incident to the IITA backend through its webhook.
    Needs the IITA_API_KEY environment variable (the same value as INGEST_API_KEY in .env)."""
    key = os.environ.get("IITA_API_KEY")
    if not key:
        print("IITA_API_KEY is not set, so the incident was NOT sent.")
        return
    base = os.environ.get("IITA_URL", "http://localhost:8000")
    health = "passing" if row["healthy"] else "failing"
    payload = {
        "server": "TEST-SERVER-01",
        "incident_type": "High CPU Usage",
        "severity": "High",
        "assigned_team": "Server Support",
        "cpu_usage": min(100.0, float(row["system_cpu_pct"])),
        "description": (
            f"Incident Lab fault '{kind}' (seed {seed}). TestApp used {row['app_cpu_pct']}% of one core, "
            f"external load used {row['sidecar_cpu_pct']}% of one core, health check {health}."
        ),
        "source": "lab",
    }
    request = urllib.request.Request(
        base + "/api/webhooks/incidents",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "X-API-Key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            print("Incident sent to IITA:", json.loads(response.read())["incident_number"])
    except Exception as error:
        print("Could not send the incident:", error)


def clean_state():
    state = BASE / "state"
    if state.exists():
        for f in state.glob("*"):
            f.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["persistent", "transient", "relapse", "no_effect"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--duration", type=int, default=120, help="seconds to record")
    ap.add_argument("--inject-at", type=int, default=10, help="second the fault starts")
    ap.add_argument("--restart-at", type=int, default=None, help="second of the restart action")
    ap.add_argument("--report-incident", action="store_true",
                    help="send the incident to the IITA backend 5 seconds after the fault starts")
    args = ap.parse_args()
    if args.duration > 300:
        sys.exit("Safety limit: duration must be 300 seconds or less.")

    clean_state()
    app = start_app()
    sidecar = None
    app_cache, side_cache = {}, {}
    rows = []
    psutil.cpu_percent(None)
    t0 = time.monotonic()
    try:
        for t in range(args.duration + 1):
            event = ""
            if t == args.inject_at:
                if args.kind == "no_effect":
                    sidecar = subprocess.Popen(
                        [sys.executable, str(BASE / "sidecar_load.py"), "--seed", str(args.seed)],
                        cwd=BASE)
                else:
                    call("/fault", {"kind": args.kind, "seed": args.seed})
                event = "fault_injected"
            if args.restart_at is not None and t == args.restart_at:
                kill_tree(app)                # the corrective action: restart TestApp
                app = start_app()
                app_cache.clear()
                event = (event + " restart").strip()

            t_req = time.perf_counter()
            try:
                call("/work")
                latency = round((time.perf_counter() - t_req) * 1000, 1)
            except Exception:
                latency = None
            rows.append({
                "t_s": t,
                "event": event,
                "app_cpu_pct": tree_cpu(app_cache, app.pid),
                "sidecar_cpu_pct": tree_cpu(side_cache, sidecar.pid) if sidecar else 0.0,
                "system_cpu_pct": psutil.cpu_percent(interval=None),
                "work_latency_ms": latency,
                "healthy": latency is not None and latency < HEALTHY_MS,
            })
            if args.report_incident and t == args.inject_at + 5:
                report_incident(args.kind, args.seed, rows[-1])
            time.sleep(max(0, t0 + t + 1 - time.monotonic()))
    finally:
        kill_tree(app)
        if sidecar:
            kill_tree(sidecar)
        clean_state()

    mode = "restart" if args.restart_at is not None else "control"
    out = RUNS_DIR / f"{args.kind}_seed{args.seed}_{mode}.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {out}")
    for r in rows[::10]:
        print(f"t={r['t_s']:>3}s app_cpu={r['app_cpu_pct']:>6} sidecar={r['sidecar_cpu_pct']:>5} "
              f"latency={r['work_latency_ms']} healthy={r['healthy']} {r['event']}")


if __name__ == "__main__":
    main()
