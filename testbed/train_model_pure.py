import csv
import json
import math
import random
from collections import Counter
from pathlib import Path

DATA = Path("runs/ml_training_dataset.csv")
MODEL_FILE = Path("runs/random_forest_model.json")

FEATURES = [
    "avg_app_cpu",
    "avg_sidecar_cpu",
    "avg_system_cpu",
    "avg_work_latency",
    "healthy_percent"
]

class DecisionTree:
    def __init__(self, max_depth=5, min_samples=2, feature_count=3):
        self.max_depth = max_depth
        self.min_samples = min_samples
        self.feature_count = feature_count
        self.root = None

    def fit(self, X, y):
        self.root = self.build(X, y, 0)

    def gini(self, labels):
        counts = Counter(labels)
        total = len(labels)
        return 1 - sum((n / total) ** 2 for n in counts.values())

    def build(self, X, y, depth):
        majority = Counter(y).most_common(1)[0][0]

        if (depth >= self.max_depth or len(y) < self.min_samples * 2
                or len(set(y)) == 1):
            return {"leaf": majority}

        feature_ids = random.sample(
            range(len(FEATURES)),
            min(self.feature_count, len(FEATURES))
        )

        best = None
        parent_impurity = self.gini(y)

        for feature in feature_ids:
            values = sorted(set(row[feature] for row in X))

            for i in range(len(values) - 1):
                threshold = (values[i] + values[i + 1]) / 2

                left = [j for j, row in enumerate(X)
                        if row[feature] <= threshold]
                right = [j for j, row in enumerate(X)
                         if row[feature] > threshold]

                if len(left) < self.min_samples or len(right) < self.min_samples:
                    continue

                left_y = [y[j] for j in left]
                right_y = [y[j] for j in right]

                weighted = (
                    len(left) / len(y) * self.gini(left_y)
                    + len(right) / len(y) * self.gini(right_y)
                )

                gain = parent_impurity - weighted

                if best is None or gain > best["gain"]:
                    best = {
                        "feature": feature,
                        "threshold": threshold,
                        "left": left,
                        "right": right,
                        "gain": gain
                    }

        if best is None or best["gain"] <= 0:
            return {"leaf": majority}

        left_X = [X[j] for j in best["left"]]
        left_y = [y[j] for j in best["left"]]
        right_X = [X[j] for j in best["right"]]
        right_y = [y[j] for j in best["right"]]

        return {
            "feature": best["feature"],
            "threshold": best["threshold"],
            "left": self.build(left_X, left_y, depth + 1),
            "right": self.build(right_X, right_y, depth + 1)
        }

    def predict_one(self, row):
        node = self.root
        while "leaf" not in node:
            if row[node["feature"]] <= node["threshold"]:
                node = node["left"]
            else:
                node = node["right"]
        return node["leaf"]


class RandomForest:
    def __init__(self, trees=100, seed=42):
        self.trees = trees
        self.seed = seed
        self.forest = []

    def fit(self, X, y):
        random.seed(self.seed)
        self.forest = []

        for _ in range(self.trees):
            indices = [random.randrange(len(X)) for _ in range(len(X))]
            sample_X = [X[i] for i in indices]
            sample_y = [y[i] for i in indices]

            tree = DecisionTree()
            tree.fit(sample_X, sample_y)
            self.forest.append(tree)

    def predict_one(self, row):
        votes = [tree.predict_one(row) for tree in self.forest]
        return Counter(votes).most_common(1)[0][0]


def load_data():
    with DATA.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    X = [[float(row[name]) for name in FEATURES] for row in rows]
    y = [row["fault_scenario"] for row in rows]
    groups = [row["run"] for row in rows]

    return X, y, groups


X, y, groups = load_data()

# Split by experiment, never by individual rows.
random.seed(42)
unique_runs = sorted(set(groups))
random.shuffle(unique_runs)

test_runs = set(unique_runs[:max(1, round(len(unique_runs) * 0.30))])

train_indices = [i for i, run in enumerate(groups) if run not in test_runs]
test_indices = [i for i, run in enumerate(groups) if run in test_runs]

X_train = [X[i] for i in train_indices]
y_train = [y[i] for i in train_indices]
X_test = [X[i] for i in test_indices]
y_test = [y[i] for i in test_indices]

model = RandomForest(trees=100)
model.fit(X_train, y_train)

predictions = [model.predict_one(row) for row in X_test]

correct = sum(a == b for a, b in zip(y_test, predictions))
accuracy = correct / len(y_test) * 100

print("Algorithm: Pure-Python Random Forest")
print("Trees:", len(model.forest))
print("Training experiments:", len(unique_runs) - len(test_runs))
print("Testing experiments:", len(test_runs))
print("Training rows:", len(train_indices))
print("Testing rows:", len(test_indices))
print("Correct predictions:", correct, "/", len(test_indices))
print("Test accuracy:", round(accuracy, 2), "%")

print("\nClassification results:")
for category in sorted(set(y)):
    tp = sum(a == category and b == category
             for a, b in zip(y_test, predictions))
    actual = sum(a == category for a in y_test)
    predicted = sum(b == category for b in predictions)

    precision = tp / predicted if predicted else 0
    recall = tp / actual if actual else 0

    print(
        category,
        "| Precision:", round(precision, 2),
        "| Recall:", round(recall, 2),
        "| Actual:", actual
    )

# Save model trees and feature names.
with MODEL_FILE.open("w", encoding="utf-8") as f:
    json.dump({
        "algorithm": "Pure-Python Random Forest",
        "features": FEATURES,
        "trees": [tree.root for tree in model.forest]
    }, f, indent=2)

print("\nModel saved:", MODEL_FILE)
