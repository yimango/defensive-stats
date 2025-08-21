import csv

PLAYER_FILE = "PlayerOnIceData.csv"
TEAM_FILE   = "TeamData.csv"
OUT_FILE    = "ModifiedPlayerData.csv"

def fnum(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default

with open(PLAYER_FILE, "r", newline="") as playerdata, \
     open(TEAM_FILE, "r", newline="") as teamdata, \
     open(OUT_FILE, "w", newline="") as outfile:

    playerreader = csv.DictReader(playerdata)
    teamreader = csv.DictReader(teamdata)

    team_lookup = {row["Team"]: row for row in teamreader}

    new_cols = [
        "Team XG NOT on ice",
        "DxGA/60",
        "Team CA NOT on ice",
        "DxG/Attempt",  # delta xG per attempt
    ]
    fieldnames = playerreader.fieldnames + [c for c in new_cols if c not in playerreader.fieldnames]
    writer = csv.DictWriter(outfile, fieldnames=fieldnames)
    writer.writeheader()

    TOI_TOTAL = 60 * 82  # minutes in a full season per team (adjust if needed)

    for row in playerreader:
        team_key = row.get("Team", "").split(", ")[-1] or row.get("Team", "")
        team_row = team_lookup.get(team_key, {})

        player_xga = fnum(row.get("xGA"))
        player_toi = fnum(row.get("TOI"))
        team_xga   = fnum(team_row.get("xGA"))

        # Existing DxGA/60 pieces
        xg_not_on_ice = team_xga - player_xga
        if player_toi > 0 and (TOI_TOTAL - player_toi) > 0:
            on_rate  = (player_xga / player_toi) * 60.0
            off_rate = (xg_not_on_ice / (TOI_TOTAL - player_toi)) * 60.0
            dxga_per60 = on_rate - off_rate
        elif player_toi > 0:
            dxga_per60 = (player_xga / player_toi) * 60.0
        else:
            dxga_per60 = ""

        # ---- New: Delta xG per attempt using CA ----
        player_ca = fnum(row.get("CA"))
        team_ca   = fnum(team_row.get("CA"))
        ca_not_on_ice = team_ca - player_ca
        xg_per_att_on  = (player_xga / player_ca) if player_ca > 0 else ""
        xg_per_att_off = (xg_not_on_ice / ca_not_on_ice) if ca_not_on_ice > 0 else ""

        if isinstance(xg_per_att_on, float) and isinstance(xg_per_att_off, float):
            dxg_per_attempt = xg_per_att_on - xg_per_att_off
        else:
            dxg_per_attempt = ""  # not computable (zero/blank CA)

        # Write columns
        row["Team XG NOT on ice"] = xg_not_on_ice
        row["DxGA/60"] = dxga_per60
        row["Team CA NOT on ice"] = ca_not_on_ice
        row["DxG/Attempt"] = dxg_per_attempt

        writer.writerow(row)
