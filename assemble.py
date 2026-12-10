"""
assemble.py · M1's integration tool

Joins every member's piece, in the right order, into one main.py.

How to use:
  1. Unzip all six member zips into ONE folder, so it holds these six folders:
       M1_TeamLead_Integrator  M2_Game_Catalogue  M3_Floor_Manager
       M4_Player_Desk          M5_Card_Wallet     M6_Play_Engine
  2. From inside M1_TeamLead_Integrator run:   python assemble.py
  3. It writes main.py next to this script. Then: clean start, run every check script.

Missing pieces are skipped with a warning, so on Day 1 you can build just the
foundation (header, settings, storage, models, helpers, app + /health).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)

ORDER = [  # (member folder, piece) in main.py order
    ("M1_TeamLead_Integrator", "part0_header.py"),
    ("M3_Floor_Manager", "section1_settings.py"),
    ("M1_TeamLead_Integrator", "section2_storage.py"),
    ("M2_Game_Catalogue", "section3_models.py"),
    ("M4_Player_Desk", "section4_helpers.py"),
    ("M1_TeamLead_Integrator", "section5_app_health.py"),
    ("M2_Game_Catalogue", "endpoints_m2_games.py"),
    ("M3_Floor_Manager", "endpoints_m3_floor.py"),
    ("M4_Player_Desk", "endpoints_m4_players.py"),
    ("M5_Card_Wallet", "endpoints_m5_wallet.py"),
    ("M6_Play_Engine", "endpoints_m6_sessions.py"),
    ("M1_TeamLead_Integrator", "endpoints_m1_report.py"),
]


def read_piece(folder, name):
    for base in (os.path.join(PARENT, folder), HERE if folder.startswith("M1_") else None):
        if base and os.path.exists(os.path.join(base, name)):
            with open(os.path.join(base, name), encoding="utf-8") as f:
                return "".join(line for line in f if not line.startswith("#@"))
    return None


parts, missing = [], []
for folder, name in ORDER:
    text = read_piece(folder, name)
    if text is None:
        missing.append(f"{folder}/{name}")
    else:
        parts.append(text)

with open(os.path.join(HERE, "main.py"), "w", encoding="utf-8") as f:
    f.write("".join(parts).rstrip() + "\n")

print(f"main.py written from {len(parts)} of {len(ORDER)} pieces")
for m in missing:
    print("  missing (skipped):", m)
