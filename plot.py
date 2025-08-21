import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# ---------- Config ----------
CSV = "ModifiedPlayerData.csv"
MIN_GP = 30
MANUAL_HIGHLIGHTS = {
    # stars / debated / defensive stalwarts
    "Connor McDavid", "Auston Matthews", "Jack Hughes", "Leon Draisaitl",
    "Mitch Marner", "Patrice Bergeron", "Anze Kopitar", "Jaccob Slavin",
    "Erik Karlsson", "Evan Bouchard", "Morgan Rielly", "Aleksander Barkov",
    "Connor Bedard"
}

POINT_COLOR   = "#4a90e2"     # muted blue
HL_POINT_COLOR = "crimson"     # highlight point color
GRID_COLOR    = "#e0e0e0"

# ---------- Utility ----------
def non_overlapping_positions(target_y, ymin, ymax, min_sep):
    """
    Greedy vertical layout that enforces a minimum separation between labels.
    If we overflow the bounds, shift the whole column; if still out of bounds,
    fall back to evenly spaced positions.
    """
    if not target_y:
        return []

    target_y_sorted = sorted(target_y)
    margin = 0.01 * (ymax - ymin)
    low_bound  = ymin + margin
    high_bound = ymax - margin

    pos = []
    last = low_bound - min_sep
    for y in target_y_sorted:
        y_clamped = max(y, last + min_sep)
        pos.append(y_clamped)
        last = y_clamped

    overflow = pos[-1] - high_bound
    if overflow > 0:
        pos = [p - overflow for p in pos]
        if pos[0] < low_bound:
            # fallback: evenly distribute
            pos = list(np.linspace(low_bound, high_bound, len(pos)))
    return pos

# ---------- Load & prep ----------
df = pd.read_csv(CSV)
# Numeric columns
df["DxG/Attempt"] = pd.to_numeric(df["DxG/Attempt"], errors="coerce")
df["DxGA/60"]     = pd.to_numeric(df["DxGA/60"], errors="coerce")
df["GP"]          = pd.to_numeric(df.get("GP", 0), errors="coerce")

# Name column
if "Player" in df.columns:
    df["Name"] = df["Player"]
else:
    df["Name"] = df["Team"].str.split(", ").str[0]

# Filter GP
df = df[df["GP"] >= MIN_GP].dropna(subset=["DxG/Attempt", "DxGA/60"])

x = df["DxG/Attempt"].values
y = df["DxGA/60"].values
names = df["Name"].values

# Regression (line of best fit)
m, b = np.polyfit(x, y, 1)

# Extremes: best/worst by both axes
top_dxga   = df.nsmallest(3, "DxGA/60")["Name"]
worst_dxga = df.nlargest(3,  "DxGA/60")["Name"]
top_dxgatt = df.nlargest(3,  "DxG/Attempt")["Name"]
worst_dxgatt = df.nsmallest(3, "DxG/Attempt")["Name"]

highlight_set = set(MANUAL_HIGHLIGHTS) | set(top_dxga) | set(worst_dxga) | set(top_dxgatt) | set(worst_dxgatt)

# Collect highlight rows
hl_df = df[df["Name"].isin(highlight_set)].copy()

# Split highlights left/right of median x for clean columns
x_med = np.median(x)
left_side  = hl_df[hl_df["DxG/Attempt"] <  x_med].copy()
right_side = hl_df[hl_df["DxG/Attempt"] >= x_med].copy()

# Compute label columns X (outside plot area)
x_min, x_max = float(np.min(x)), float(np.max(x))
y_min, y_max = float(np.min(y)), float(np.max(y))
x_span, y_span = (x_max - x_min), (y_max - y_min)

label_dx = 0.03 * x_span  # how far labels sit outside
x_label_left  = x_min - label_dx
x_label_right = x_max + label_dx

# Vertical spacing for labels
min_sep = 0.085 * y_span  # min vertical separation between labels

# Allocate non-overlapping Y positions for each side
left_targets  = left_side["DxGA/60"].tolist()
right_targets = right_side["DxGA/60"].tolist()

left_positions  = non_overlapping_positions(left_targets,  y_min, y_max, min_sep)
right_positions = non_overlapping_positions(right_targets, y_min, y_max, min_sep)

# Map back to rows (sorted by target y)
left_side_sorted  = left_side.sort_values("DxGA/60").reset_index(drop=True)
right_side_sorted = right_side.sort_values("DxGA/60").reset_index(drop=True)
left_side_sorted["label_y"]  = left_positions
right_side_sorted["label_y"] = right_positions

# ---------- Plot ----------
plt.rcParams.update({
    "axes.edgecolor": "black",
    "axes.linewidth": 1.0,
    "axes.grid": True,
    "grid.color": GRID_COLOR,
    "grid.linestyle": "--",
    "grid.linewidth": 0.8,
    "axes.facecolor": "white",
    "font.size": 13,
    "figure.dpi": 120,
    "font.family": "DejaVu Sans",
})

fig, ax = plt.subplots(figsize=(13, 8))

# Background points
ax.scatter(x, y, s=42, color=POINT_COLOR, alpha=0.35, edgecolor="none", zorder=1)

# Regression line
x_vals = np.linspace(x_min, x_max, 200)
ax.plot(x_vals, m*x_vals + b, color="black", linestyle="--", linewidth=2, zorder=2)

# Quadrants (median splits)
y_med = np.median(y)
ax.axvline(x_med, color="gray", linestyle="--", linewidth=1)
ax.axhline(y_med, color="gray", linestyle="--", linewidth=1)

# Quadrant labels (x = chance quality, y = chance volume)
quad_labels = [
    ("Low Danger, Low Volume",  x_min, y_min, "left",  "bottom"),
    ("High Danger, Low Volume", x_max, y_min, "right", "bottom"),
    ("Low Danger, High Volume", x_min, y_max, "left",  "top"),
    ("High Danger, High Volume",x_max, y_max, "right", "top"),
]
for text, qx, qy, ha, va in quad_labels:
    ax.text(qx, qy, text,
            ha=ha, va=va,
            fontsize=13, weight="bold",
            bbox=dict(boxstyle="round,pad=0.35", fc="white", alpha=0.9, ec="none"),
            zorder=5)

# Highlight points (bolder, on top)
ax.scatter(hl_df["DxG/Attempt"], hl_df["DxGA/60"],
           s=130, color=HL_POINT_COLOR, edgecolor="black", linewidth=1.2, zorder=3)

# LEFT column labels + arrows
for _, r in left_side_sorted.iterrows():
    px, py = r["DxG/Attempt"], r["DxGA/60"]
    ly = r["label_y"]
    ax.annotate(
        r["Name"],
        xy=(px, py),
        xytext=(x_label_left, ly),
        ha="right", va="center",
        fontsize=11, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", lw=0.6),
        arrowprops=dict(
            arrowstyle="-|>",
            color="#333333", lw=1.3,
            shrinkA=5, shrinkB=5,
            connectionstyle="arc3,rad=0.0"
        ),
        zorder=4
    )

# RIGHT column labels + arrows
for _, r in right_side_sorted.iterrows():
    px, py = r["DxG/Attempt"], r["DxGA/60"]
    ly = r["label_y"]
    ax.annotate(
        r["Name"],
        xy=(px, py),
        xytext=(x_label_right, ly),
        ha="left", va="center",
        fontsize=11, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", lw=0.6),
        arrowprops=dict(
            arrowstyle="-|>",
            color="#333333", lw=1.3,
            shrinkA=5, shrinkB=5,
            connectionstyle="arc3,rad=0.0"
        ),
        zorder=4
    )

# Expand x-limits so outer columns are visible
ax.set_xlim(x_min - 0.12*x_span, x_max + 0.12*x_span)
ax.set_ylim(y_min - 0.05*y_span, y_max + 0.05*y_span)

# Titles and labels
ax.set_title("Delta xG per Attempt vs Delta xGA/60 (min 30 GP)", fontsize=20, weight="bold", pad=20)
ax.set_xlabel("Δ xG per Attempt (chance quality)", fontsize=14)
ax.set_ylabel("Δ xGA/60 (chance volume)", fontsize=14)

plt.tight_layout()
plt.savefig("dxg_scatter_publication.png", dpi=350)
plt.show()
