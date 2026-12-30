import json
from collections import Counter
from pathlib import Path

MODEL = Path("runs/random_forest_model.json")

with MODEL.open(encoding="utf-8") as f:
    model = json.load(f)

FEATURES = model["features"]

def predict_tree(node, values):
    while "leaf" not in node:
        if values[node["feature"]] <= node["threshold"]:
            node = node["left"]
        else:
            node = node["right"]
    return node["leaf"]

sample = {
    "avg_app_cpu": 120.0,
    "avg_sidecar_cpu": 0.0,
    "avg_system_cpu": 38.0,
    "avg_work_latency": 325.0,
    "healthy_percent": 0.0
}

values = [sample[name] for name in FEATURES]

votes = [
    predict_tree(tree, values)
    for tree in model["trees"]
]

counts = Counter(votes)
prediction, votes_received = counts.most_common(1)[0]

print("Input evidence:", sample)
print("Predicted fault scenario:", prediction)
print("Votes:", dict(counts))
print("Tree agreement:", round(votes_received / len(votes) * 100, 2), "%")
