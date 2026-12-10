#@ section2_storage.py · owner M1 (Team Lead & Integrator)
#@ section 2 · Storage: file paths, starter data, save_data, safe load_data
# ════════════════════════════════════════════════════════════════════════
# 2 · Storage                                               (lead: M1)
#     Four JSON files next to main.py. The first start writes the starter
#     data; deleting the files gives a fresh start; a restart keeps all.
# ════════════════════════════════════════════════════════════════════════

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GAMES_FILE = os.path.join(BASE_DIR, "games.json")
PLAYERS_FILE = os.path.join(BASE_DIR, "players.json")
SESSIONS_FILE = os.path.join(BASE_DIR, "sessions.json")
RECHARGES_FILE = os.path.join(BASE_DIR, "recharges.json")

STARTER_GAMES = [
    {"id": 1, "name": "Turbo Racer", "category": "racing", "cost_per_play": 60, "min_age": 8, "status": "working"},
    {"id": 2, "name": "Galaxy Blaster", "category": "shooter", "cost_per_play": 50, "min_age": 10, "status": "working"},
    {"id": 3, "name": "Hoop Shot", "category": "sports", "cost_per_play": 40, "min_age": 5, "status": "working"},
    {"id": 4, "name": "Dance Beat", "category": "rhythm", "cost_per_play": 50, "min_age": 6, "status": "maintenance"},
    {"id": 5, "name": "Zombie Zone VR", "category": "vr", "cost_per_play": 150, "min_age": 13, "status": "working"},
]

STARTER_PLAYERS = [
    {"id": 1, "name": "Aarav Sharma", "phone": "9876500001", "age": 15, "balance": 500},
    {"id": 2, "name": "Diya Patel", "phone": "9876500002", "age": 9, "balance": 200},
    {"id": 3, "name": "Kabir Singh", "phone": "9876500003", "age": 22, "balance": 2000},
    {"id": 4, "name": "Rohan Mehta", "phone": "9876500004", "age": 30, "balance": 0},
]


def save_data(path, data):
    """Write one list to its JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_data(path, starter):
    """Read one list from its JSON file.

    A missing file is the first start: write the starter data.
    A damaged file must not crash the server: keep it as <file>.bad,
    print a warning, and start that file again from the starter data.
    """
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("the file must hold a JSON list")
        return data
    except FileNotFoundError:
        pass                                    # first start: fall through
    except ValueError:                          # bad JSON, bad encoding, or not a list
        print(f"WARNING: {path} is damaged; kept a copy as {path}.bad and started it again")
        os.replace(path, path + ".bad")
    data = copy.deepcopy(starter)               # never hand out the starter list itself
    save_data(path, data)
    return data


games = load_data(GAMES_FILE, STARTER_GAMES)
players = load_data(PLAYERS_FILE, STARTER_PLAYERS)
sessions = load_data(SESSIONS_FILE, [])
recharges = load_data(RECHARGES_FILE, [])


