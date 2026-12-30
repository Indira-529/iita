import json
from collections import Counter
from pathlib import Path

MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "ml_models"
    / "random_forest_model.json"
)

with MODEL_PATH.open(encoding="utf-8") as file:
    MODEL = json.load(file)

FEATURES = MODEL["features"]


def _predict_tree(node, values):
    while "leaf" not in node:
        if values[node["feature"]] <= node["threshold"]:
            node = node["left"]
        else:
            node = node["right"]

    return node["leaf"]


def predict_fault(evidence: dict) -> dict:
    missing = [name for name in FEATURES if name not in evidence]

    if missing:
        raise ValueError(f"Missing ML features: {missing}")

    values = [float(evidence[name]) for name in FEATURES]

    votes = [
        _predict_tree(tree, values)
        for tree in MODEL["trees"]
    ]

    counts = Counter(votes)
    prediction, vote_count = counts.most_common(1)[0]

    return {
        "predicted_fault_scenario": prediction,
        "tree_votes": dict(counts),
        "tree_agreement_percent": round(
            vote_count / len(votes) * 100, 2
        ),
        "model": MODEL["algorithm"],
        "experimental_model": True
    }
