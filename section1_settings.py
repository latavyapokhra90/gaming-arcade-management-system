#@ section1_settings.py · owner M3 (Floor Manager)
#@ section 1 · Settings: every limit and the allowed status moves
#@ This is one piece of main.py; it does not run on its own. M1 joins all the
#@ pieces with assemble.py. Lines starting with #@ are removed when joining.
# ════════════════════════════════════════════════════════════════════════
# 1 · Settings                                              (lead: M3)
#     Every limit lives here. A live change is a one-line edit.
# ════════════════════════════════════════════════════════════════════════

ROLES = ["player", "staff", "manager"]

MIN_RECHARGE = 100            # ₹ smallest top-up
MAX_RECHARGE = 5000           # ₹ largest single top-up
MAX_BALANCE = 10000           # ₹ a card can never hold more than this
BONUS_FROM = 1000             # top-ups of ₹1000 or more earn a bonus...
BONUS_PERCENT = 10            # ...of 10%

ALLOWED_GAME_MOVES = {
    "working": ["maintenance", "retired"],
    "maintenance": ["working", "retired"],
    "retired": [],                       # final: a retired machine never comes back
}


