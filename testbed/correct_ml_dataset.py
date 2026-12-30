import pandas as pd

path = "runs/ml_training_dataset.csv"
df = pd.read_csv(path)

df = df.rename(columns={"incident_category": "fault_scenario"})

df["fault_source"] = df["fault_scenario"].map({
    "Persistent CPU Load": "Application CPU Load",
    "Transient CPU Load": "Application CPU Load",
    "Relapsing CPU Load": "Application CPU Load",
    "External CPU Load": "External CPU Load"
})

df.to_csv(path, index=False)

print("Dataset updated.")
print("\nFault scenarios:")
print(df["fault_scenario"].value_counts())

print("\nFault sources:")
print(df["fault_source"].value_counts())

print("\nColumns:")
print(df.columns.tolist())
