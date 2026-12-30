import pandas as pd
from pathlib import Path

RUNS = Path("runs")
OUTPUT = RUNS / "ml_training_dataset.csv"

records = []

for file in RUNS.glob("*.csv"):
    if file.name in ("experiment_summary.csv", OUTPUT.name):
        continue

    df = pd.read_csv(file)

    if len(df) != 121:
        continue

    kind = next(
        (k for k in ["no_effect", "persistent", "transient", "relapse"]
         if file.stem.startswith(k + "_")),
        None
    )

    if kind is None:
        continue

    label = {
        "no_effect": "External CPU Load",
        "persistent": "Persistent CPU Load",
        "transient": "Transient CPU Load",
        "relapse": "Relapsing CPU Load"
    }[kind]

    for start, end, phase in [
        (15, 39, "fault"),
        (40, 69, "post_action"),
        (70, 120, "late")
    ]:
        section = df[(df.t_s >= start) & (df.t_s <= end)]

        records.append({
            "run": file.stem,
            "phase": phase,
            "avg_app_cpu": section.app_cpu_pct.mean(),
            "avg_sidecar_cpu": section.sidecar_cpu_pct.mean(),
            "avg_system_cpu": section.system_cpu_pct.mean(),
            "avg_work_latency": section.work_latency_ms.mean(),
            "healthy_percent": section.healthy.astype(bool).mean() * 100,
            "incident_category": label
        })

result = pd.DataFrame(records)
result.to_csv(OUTPUT, index=False)

print("Dataset:", OUTPUT)
print("Rows:", len(result))
print("\nCategory distribution:")
print(result.incident_category.value_counts())
print("\nPreview:")
print(result.head(10).to_string(index=False))
