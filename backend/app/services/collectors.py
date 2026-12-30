"""Evidence collectors. Each function READS one kind of information from this machine.

Safety rules:
  * collectors only read, they never change anything on the computer
  * the one PowerShell command used is fixed text, no user input is ever put in it
  * only process NAMES are collected, not command lines or user names
These functions do not use the database or settings, so they are easy to test.
"""
import json
import platform
import subprocess
import time
import urllib.request
from collections import deque
from pathlib import Path

import psutil

HEALTHY_MS = 200   # the test app counts as healthy if /work answers faster than this


class CollectorUnavailable(Exception):
    """This evidence cannot be collected here (wrong operating system, file missing, ...)."""


def collect_system() -> dict:
    """Overall CPU, memory and disk use. Takes about 1 second (CPU is measured over 1 second)."""
    cpu = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(Path.home().anchor or "/")
    return {
        "cpu_percent": cpu,
        "cpu_cores": psutil.cpu_count(logical=True),
        "ram_percent": memory.percent,
        "ram_used_mb": round(memory.used / 1048576),
        "ram_total_mb": round(memory.total / 1048576),
        "disk_percent": disk.percent,
    }


def collect_processes(limit: int = 8) -> dict:
    """The busiest programs. CPU % is per core: 100 means one full core. Takes about 1 second."""
    tracked = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            proc.cpu_percent(None)          # the first call only starts the measurement
            tracked.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    time.sleep(1)

    rows = []
    for proc in tracked:
        try:
            rows.append({
                "pid": proc.pid,
                "name": proc.info.get("name") or "unknown",
                "cpu_percent": proc.cpu_percent(None),
                "memory_mb": round(proc.memory_info().rss / 1048576, 1),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return {
        "process_count": len(rows),
        "top_by_cpu": sorted(rows, key=lambda r: r["cpu_percent"], reverse=True)[:limit],
        "top_by_memory": sorted(rows, key=lambda r: r["memory_mb"], reverse=True)[:limit],
    }


def collect_services(names: list[str]) -> dict:
    """Status of selected Windows services."""
    if not hasattr(psutil, "win_service_get"):
        raise CollectorUnavailable("Windows services can only be read on Windows")
    services = []
    for name in names:
        try:
            info = psutil.win_service_get(name).as_dict()
            services.append({
                "name": name,
                "display_name": info.get("display_name"),
                "status": info.get("status"),
                "start_type": info.get("start_type"),
            })
        except psutil.NoSuchProcess:
            services.append({"name": name, "display_name": None, "status": "not found", "start_type": None})
    return {"services": services}


def collect_app_health(base_url: str) -> dict:
    """Asks the test application whether it is alive and how fast it answers."""
    try:
        started = time.perf_counter()
        urllib.request.urlopen(base_url + "/health", timeout=2).read()
        health_ms = round((time.perf_counter() - started) * 1000, 1)
        started = time.perf_counter()
        urllib.request.urlopen(base_url + "/work", timeout=3).read()
        work_ms = round((time.perf_counter() - started) * 1000, 1)
    except Exception as error:
        # "Not reachable" is itself important evidence, so it is data, not a failure.
        return {"reachable": False, "error": f"{type(error).__name__}: {error}"}
    return {
        "reachable": True,
        "health_endpoint_ms": health_ms,
        "work_ms": work_ms,
        "healthy": work_ms < HEALTHY_MS,
        "threshold_ms": HEALTHY_MS,
    }


def collect_app_log(path: Path, lines: int = 20) -> dict:
    """The last lines of the application's own log file."""
    if not path.exists():
        raise CollectorUnavailable(f"Log file not found: {path}")
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        tail = deque(handle, maxlen=lines)
    return {"path": str(path), "lines": [line.rstrip()[:300] for line in tail]}


def parse_event_json(text: str) -> list[dict]:
    """PowerShell prints one object (not a list) when there is exactly one event."""
    text = (text or "").strip()
    if not text:
        return []
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    events = []
    for item in data:
        events.append({
            "time": item.get("time"),
            "log": item.get("log"),
            "source": item.get("source"),
            "event_id": item.get("event_id"),
            "level": item.get("level"),
            "message": (item.get("message") or "")[:300],
        })
    return events


# Fixed command. Nothing from a user or an incident is ever inserted into it.
_EVENT_SCRIPT = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    "$ErrorActionPreference='SilentlyContinue'; "
    "Get-WinEvent -FilterHashtable @{LogName='Application','System'; Level=1,2,3; "
    "StartTime=(Get-Date).AddMinutes(-{MINUTES})} -MaxEvents {MAX} | "
    "Select-Object @{n='time';e={$_.TimeCreated.ToString('o')}}, @{n='log';e={$_.LogName}}, "
    "@{n='source';e={$_.ProviderName}}, @{n='event_id';e={$_.Id}}, "
    "@{n='level';e={$_.LevelDisplayName}}, @{n='message';e={($_.Message -replace '\\s+',' ')}} | "
    "ConvertTo-Json -Compress"
)


def collect_event_log(minutes: int = 30, max_events: int = 15) -> dict:
    """Recent errors and warnings from the Windows Application and System event logs."""
    if platform.system() != "Windows":
        raise CollectorUnavailable("The Windows Event Log can only be read on Windows")
    script = _EVENT_SCRIPT.replace("{MINUTES}", str(int(minutes))).replace("{MAX}", str(int(max_events)))
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
    except FileNotFoundError:
        raise CollectorUnavailable("powershell.exe was not found")
    except subprocess.TimeoutExpired:
        raise CollectorUnavailable("Reading the event log took longer than 30 seconds")
    events = parse_event_json(result.stdout)
    return {"window_minutes": minutes, "event_count": len(events), "events": events}
