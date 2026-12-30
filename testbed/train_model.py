import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import accuracy_score, classification_report
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer

df = pd.read_csv("runs/ml_training_dataset.csv")

features = [
    "avg_app_cpu",
    "avg_sidecar_cpu",
    "avg_system_cpu",
    "avg_work_latency",
    "healthy_percent"
]

X = df[features]
y = df["fault_scenario"]
groups = df["run"]

splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=0.30,
    random_state=42
)

train_idx, test_idx = next(splitter.split(X, y, groups))

X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

model = make_pipeline(
    SimpleImputer(strategy="median"),
    RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        class_weight="balanced"
    )
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)

print("Training experiments:", groups.iloc[train_idx].nunique())
print("Testing experiments:", groups.iloc[test_idx].nunique())
print("Training rows:", len(train_idx))
print("Testing rows:", len(test_idx))
print("\nAccuracy:", round(accuracy_score(y_test, predictions) * 100, 2), "%")
print("\nClassification report:")
print(classification_report(y_test, predictions, zero_division=0))

import joblib
joblib.dump(model, "runs/random_forest_model.joblib")
print("\nModel saved: runs/random_forest_model.joblib")
