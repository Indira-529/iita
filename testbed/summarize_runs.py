import csv
from pathlib import Path
from statistics import mean

RUNS = Path(__file__).parent / "runs"
OUTPUT = RUNS / "experiment_summary.csv"

SCENARIOS = {
    "no_effect": "No effect",
    "persistent": "Fault persists",
    "transient": "Self-recovered",
    "relapse": "Relapsed",
}

def average(rows, field):
    values = [
        float(r[field])
        for r in rows
        if r[field] not in ("", "None")
    ]
    return round(mean(values), 2) if values else None

results = []

for file in sorted(RUNS.glob("*.csv")):
    if file.name == OUTPUT.name:
        continue

    with open(file, newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows or int(rows[-1]["t_s"]) < 120:
        print("Skipped incomplete:", file.name)
        continue

    kind = next(
        (name for name in SCENARIOS if file.stem.startswith(name + "_")),
        None
    )

    if kind is None:
        continue

    mode = file.stem.rsplit("_", 1)[-1]

    if kind == "persistent" and mode == "restart":
        expected = "Recovered"
    else:
        expected = SCENARIOS[kind]

    def window(start, end):
        return [
            r for r in rows
            if start <= int(r["t_s"]) <= end
        ]

    baseline = window(0, 9)
    during_fault = window(15, 39)
    after_action = window(40, 69)
    late = window(70, 120)

    results.append({
        "run": file.stem,
        "fault_kind": kind,
        "mode": mode,
        "expected_behavior": expected,
        "baseline_latency_ms": average(baseline, "work_latency_ms"),
        "fault_latency_ms": average(during_fault, "work_latency_ms"),
        "after_action_latency_ms": average(after_action, "work_latency_ms"),
        "late_latency_ms": average(late, "work_latency_ms"),
        "fault_app_cpu": average(during_fault, "app_cpu_pct"),
        "fault_sidecar_cpu": average(during_fault, "sidecar_cpu_pct"),
        "after_action_app_cpu": average(after_action, "app_cpu_pct"),
        "after_action_sidecar_cpu": average(after_action, "sidecar_cpu_pct"),
        "after_action_healthy_percent": round(
            100 * sum(r["healthy"].lower() == "true" for r in after_action)
            / len(after_action), 2
        ) if after_action else None,
        "late_healthy_percent": round(
            100 * sum(r["healthy"].lower() == "true" for r in late)
            / len(late), 2
        ) if late else None,
    })

with open(OUTPUT, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("Created:", OUTPUT)
print("Complete experiments:", len(results))

for row in results:
    print(row["run"], "->", row["expected_behavior"])
