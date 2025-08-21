import pandas as pd

# Load your data
df = pd.read_csv("ModifiedPlayerData.csv")

# Ensure numeric
df["GP"] = pd.to_numeric(df.get("GP", 0), errors="coerce")
df["DxG/Attempt"] = pd.to_numeric(df["DxG/Attempt"], errors="coerce")
df["DxGA/60"] = pd.to_numeric(df["DxGA/60"], errors="coerce")

# Player name column
if "Player" in df.columns:
    df["Name"] = df["Player"]
else:
    df["Name"] = df["Team"].str.split(", ").str[0]

# Filter
filtered = df[df["GP"] >= 30][["Name", "DxG/Attempt", "DxGA/60"]]

# Save to new CSV
filtered.to_csv("FilteredPlayers.csv", index=False)

print("Wrote FilteredPlayers.csv with", len(filtered), "players")