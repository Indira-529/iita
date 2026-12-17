
import platform
import time

import psutil


def collect_system_metrics():
    """Collect current CPU and memory usage."""

    cpu_usage = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()

    return {
        "operating_system": platform.platform(),
        "hostname": platform.node(),
        "cpu_usage": cpu_usage,
        "ram_usage": memory.percent,
        "ram_total_gb": round(memory.total / (1024 ** 3), 2),
        "ram_available_gb": round(memory.available / (1024 ** 3), 2),
        "collected_timestamp": time.time(),
    }


def collect_top_processes(limit=5):
    """Collect processes using the most memory."""

    processes = []

    for process in psutil.process_iter(
        ["pid", "name", "memory_info", "cpu_percent"]
    ):
        try:
            info = process.info
            memory = info["memory_info"]

            if memory is None:
                continue

            processes.append({
                "pid": info["pid"],
                "name": info["name"],
                "memory_mb": round(memory.rss / (1024 ** 2), 2),
                "cpu_percent": info["cpu_percent"],
            })

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    processes.sort(
        key=lambda item: item["memory_mb"],
        reverse=True
    )

    return processes[:limit]

def collect_windows_services():
    """Collect the status of selected Windows services."""

    if platform.system() != "Windows":
        return {
            "available": False,
            "message": "Windows service monitoring is unavailable."
        }

    services_to_check = [
        "EventLog",
        "Schedule",
        "Winmgmt",
        "W32Time",
    ]

    results = []

    for service_name in services_to_check:
        try:
            service = psutil.win_service_get(service_name)
            service_info = service.as_dict()

            results.append({
                "service_name": service_name,
                "display_name": service_info.get("display_name"),
                "status": service_info.get("status"),
                "start_type": service_info.get("start_type"),
            })

        except psutil.Error:
            results.append({
                "service_name": service_name,
                "status": "Unknown",
            })

    return {
        "available": True,
        "services": results,
    }

import subprocess
import json


def collect_windows_events(limit=10):
    """Collect recent Windows System errors and warnings."""

    if platform.system() != "Windows":
        return {
            "available": False,
            "message": "Windows Event Logs are unavailable."
        }

    command = (
        "Get-WinEvent -FilterHashtable "
        "@{LogName='System'; Level=2,3} -MaxEvents "
        f"{limit} -ErrorAction SilentlyContinue | "
        "Select-Object TimeCreated, Id, ProviderName, "
        "LevelDisplayName, Message | ConvertTo-Json -Depth 3"
    )

    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

        if result.returncode != 0:
            return {
                "available": False,
                "message": result.stderr.strip() or "Event log query failed."
            }

        output = result.stdout.strip()

        if not output:
            events = []
        else:
            events = json.loads(output)
            if isinstance(events, dict):
                events = [events]

        return {
            "available": True,
            "count": len(events),
            "events": events,
        }

    except (subprocess.TimeoutExpired, json.JSONDecodeError, OSError) as exc:
        return {
            "available": False,
            "message": str(exc),
        }

def collect_all_evidence():
    """Collect all available Windows investigation evidence."""

    return {
        "system_metrics": collect_system_metrics(),
        "top_processes": collect_top_processes(limit=5),
        "windows_services": collect_windows_services(),
        "windows_events": collect_windows_events(limit=10),
        "collection_status": "completed",
    }