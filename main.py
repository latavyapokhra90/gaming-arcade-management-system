"""
Gaming Arcade Management System
================================
A FastAPI service that runs a game arcade: players top up a play card at the
counter, swipe it at machines to play, and the manager watches the business.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload   
    then open http://127.0.0.1:8000/docs

Clean start: stop the server, delete the four .json files, start it again.

The file has five sections, always in this order:
    1 · Settings    2 · Storage    3 · Models    4 · Helpers    5 · Endpoints
"""

import copy
import json
import os
from datetime import date
from typing import List, Literal, Optional

from fastapi import FastAPI, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field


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


# ════════════════════════════════════════════════════════════════════════
# 3 · Models                                                (lead: M2)
#     In models = what callers send (validated with Field).
#     Out models = what we send back (response_model=...).
# ════════════════════════════════════════════════════════════════════════

Category = Literal["racing", "shooter", "sports", "rhythm", "classic", "vr"]
GameStatus = Literal["working", "maintenance", "retired"]
SessionStatus = Literal["active", "completed"]


class GameIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=40)
    category: Category
    cost_per_play: int = Field(..., ge=10, le=500)
    min_age: int = Field(0, ge=0, le=18)


class GameStatusIn(BaseModel):
    status: GameStatus


class GameOut(BaseModel):
    id: int
    name: str
    category: str
    cost_per_play: int
    min_age: int
    status: str


class PlayerIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=60)
    phone: str = Field(..., pattern=r"^[6-9]\d{9}$")     # 10 digits, starts 6-9
    age: int = Field(..., ge=3, le=100)


class PlayerOut(BaseModel):
    id: int
    name: str
    phone: str
    age: int
    balance: int


class RechargeIn(BaseModel):
    amount: int = Field(..., ge=MIN_RECHARGE, le=MAX_RECHARGE)


class RechargeOut(BaseModel):
    id: int
    player_id: int
    amount: int
    bonus: int
    balance_after: int
    recharged_on: str


class SessionIn(BaseModel):
    player_id: int = Field(..., gt=0)
    game_id: int = Field(..., gt=0)


class SessionEnd(BaseModel):
    score: int = Field(..., ge=0, le=1_000_000)


class SessionOut(BaseModel):
    id: int
    player_id: int
    game_id: int
    started_on: str
    ended_on: Optional[str]
    cost: int
    score: Optional[int]
    status: str


class StatsOut(BaseModel):
    total_games: int
    games_in_maintenance: int
    total_players: int
    active_sessions: int
    completed_sessions: int
    revenue: int
    money_recharged: int
    money_on_cards: int
    most_played_game_id: Optional[int]
    top_score: Optional[int]
    plays_today: int


# ════════════════════════════════════════════════════════════════════════
# 4 · Helpers                                               (lead: M4)
#     One helper per lookup (raises the 404), plus the small formulas.
# ════════════════════════════════════════════════════════════════════════

def check_role(x_role, allowed):
    """401 if we don't know who you are; 403 if your role may not do this."""
    if x_role not in ROLES:
        raise HTTPException(401, "Send the header X-Role with the value player, staff or manager")
    if x_role not in allowed:
        raise HTTPException(403, f"The role '{x_role}' is not allowed to do this")


def find_game(game_id):
    for g in games:
        if g["id"] == game_id:
            return g
    raise HTTPException(404, f"No game with id {game_id}")


def find_player(player_id):
    for p in players:
        if p["id"] == player_id:
            return p
    raise HTTPException(404, f"No player with id {player_id}")


def find_session(session_id):
    for s in sessions:
        if s["id"] == session_id:
            return s
    raise HTTPException(404, f"No session with id {session_id}")


def next_id(items):
    """One more than the biggest id in the list (1 for an empty list)."""
    return max((x["id"] for x in items), default=0) + 1


def same_name(a, b):
    """Names match ignoring case and outer spaces: 'turbo racer ' == 'Turbo Racer'."""
    return a.strip().lower() == b.strip().lower()


def recharge_bonus(amount):
    """BONUS_PERCENT extra on top-ups of BONUS_FROM or more (whole rupees, rounded down)."""
    if amount >= BONUS_FROM:
        return amount * BONUS_PERCENT // 100
    return 0


def active_session_of_player(player_id):
    for s in sessions:
        if s["player_id"] == player_id and s["status"] == "active":
            return s
    return None


def active_session_on_game(game_id):
    for s in sessions:
        if s["game_id"] == game_id and s["status"] == "active":
            return s
    return None


# ════════════════════════════════════════════════════════════════════════
# 5 · Endpoints
#     Every endpoint that changes data follows the same five steps:
#     1 role  ·  2 exists (404)  ·  3 rules (409)  ·  4 change, then save  ·  5 reply
# ════════════════════════════════════════════════════════════════════════

app = FastAPI(
    title="Gaming Arcade Management System",
    description="Send the header X-Role with player, staff or manager. "
                "Add ?today=YYYY-MM-DD where offered to pretend it is another day.",
)


# ┌── ALL · Foundation: GET /health (built together, owner M1) ─────────
@app.get("/health")
def health():
    return {"status": "ok"}
# └── end ALL ───────────────────────────────────────────────────────────


# ┌── M2 · Game catalogue ───────────────────────────────────────────────
@app.get("/games", response_model=List[GameOut])
def list_games(category: Optional[Category] = None,
               status: Optional[GameStatus] = None,
               max_cost: Optional[int] = Query(None, ge=0)):
    result = []
    for g in games:
        if category is not None and g["category"] != category:
            continue
        if status is not None and g["status"] != status:
            continue
        if max_cost is not None and g["cost_per_play"] > max_cost:
            continue
        result.append(g)
    return result


@app.get("/games/{game_id}", response_model=GameOut)
def get_game(game_id: int):
    return find_game(game_id)


@app.post("/games", status_code=201, response_model=GameOut)
def add_game(body: GameIn, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["manager"])
    for g in games:                                                   # R9
        if same_name(g["name"], body.name):
            raise HTTPException(409, "A game with this name already exists")
    game = {"id": next_id(games), "name": body.name.strip(), "category": body.category,
            "cost_per_play": body.cost_per_play, "min_age": body.min_age, "status": "working"}
    games.append(game)
    save_data(GAMES_FILE, games)
    return game
# └── end M2 ────────────────────────────────────────────────────────────


# ┌── M3 · Floor manager ────────────────────────────────────────────────
@app.patch("/games/{game_id}/status", response_model=GameOut)
def move_game(game_id: int, body: GameStatusIn, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["staff", "manager"])
    game = find_game(game_id)
    if body.status not in ALLOWED_GAME_MOVES[game["status"]]:         # R8
        raise HTTPException(409, f"A game cannot move from {game['status']} to {body.status}")
    if active_session_on_game(game_id):                               # R8
        raise HTTPException(409, "This machine is in use")
    game["status"] = body.status
    save_data(GAMES_FILE, games)
    return game


@app.delete("/games/{game_id}", status_code=204)
def delete_game(game_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["manager"])
    game = find_game(game_id)
    if active_session_on_game(game_id):                               # R8
        raise HTTPException(409, "This machine is in use")
    games.remove(game)
    save_data(GAMES_FILE, games)
    return Response(status_code=204)
# └── end M3 ────────────────────────────────────────────────────────────


# ┌── M4 · Player desk ──────────────────────────────────────────────────
@app.post("/players", status_code=201, response_model=PlayerOut)
def add_player(body: PlayerIn, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["staff", "manager"])
    for p in players:                                                 # R9
        if p["phone"] == body.phone:
            raise HTTPException(409, "This phone number is already registered")
    player = {"id": next_id(players), "name": body.name.strip(), "phone": body.phone,
              "age": body.age, "balance": 0}
    players.append(player)
    save_data(PLAYERS_FILE, players)
    return player


@app.get("/players", response_model=List[PlayerOut])
def list_players(min_balance: Optional[int] = Query(None, ge=0),
                 x_role: Optional[str] = Header(None)):
    check_role(x_role, ["staff", "manager"])
    if min_balance is None:
        return players
    return [p for p in players if p["balance"] >= min_balance]


@app.get("/players/{player_id}", response_model=PlayerOut)
def get_player(player_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ROLES)
    return find_player(player_id)
# └── end M4 ────────────────────────────────────────────────────────────


# ┌── M5 · Card wallet ──────────────────────────────────────────────────
@app.post("/players/{player_id}/recharge", status_code=201, response_model=RechargeOut)
def recharge(player_id: int, body: RechargeIn, x_role: Optional[str] = Header(None),
             today: Optional[date] = None):
    check_role(x_role, ["staff", "manager"])                          # 1 · role
    player = find_player(player_id)                                   # 2 · exists
    bonus = recharge_bonus(body.amount)
    if player["balance"] + body.amount + bonus > MAX_BALANCE:         # 3 · rule R6
        raise HTTPException(409, f"A card cannot hold more than ₹{MAX_BALANCE}")
    player["balance"] += body.amount + bonus                          # 4 · change, then save
    record = {"id": next_id(recharges), "player_id": player["id"], "amount": body.amount,
              "bonus": bonus, "balance_after": player["balance"],
              "recharged_on": (today or date.today()).isoformat()}
    recharges.append(record)
    save_data(PLAYERS_FILE, players)
    save_data(RECHARGES_FILE, recharges)
    return record                                                     # 5 · reply 201


@app.get("/recharges", response_model=List[RechargeOut])
def list_recharges(player_id: Optional[int] = Query(None, gt=0),
                   x_role: Optional[str] = Header(None)):
    check_role(x_role, ["staff", "manager"])
    if player_id is None:
        return recharges
    return [r for r in recharges if r["player_id"] == player_id]


@app.delete("/players/{player_id}", status_code=204)
def delete_player(player_id: int, x_role: Optional[str] = Header(None)):
    check_role(x_role, ["manager"])
    player = find_player(player_id)
    if active_session_of_player(player_id):                           # R8
        raise HTTPException(409, "This player is playing a game right now")
    if player["balance"] > 0:                                         # R8
        raise HTTPException(409, "Refund the card balance before closing the card")
    players.remove(player)
    save_data(PLAYERS_FILE, players)
    return Response(status_code=204)
# └── end M5 ────────────────────────────────────────────────────────────


# ┌── M6 · Play engine ──────────────────────────────────────────────────
@app.post("/sessions", status_code=201, response_model=SessionOut)
def start_session(body: SessionIn, x_role: Optional[str] = Header(None),
                  today: Optional[date] = None):
    check_role(x_role, ["player", "staff"])                           # 1 · role
    player = find_player(body.player_id)                              # 2 · exists
    game = find_game(body.game_id)
    if game["status"] != "working":                                   # 3 · rules, first failure stops
        raise HTTPException(409, "This machine is not working right now")       # R1
    if player["age"] < game["min_age"]:
        raise HTTPException(409, f"This game is for ages {game['min_age']}+")  # R2
    if active_session_of_player(player["id"]):
        raise HTTPException(409, "This player is already playing another game") # R3
    if active_session_on_game(game["id"]):
        raise HTTPException(409, "This machine is in use")                      # R4
    if player["balance"] < game["cost_per_play"]:
        raise HTTPException(409, "Not enough balance on the card")              # R5
    player["balance"] -= game["cost_per_play"]                        # 4 · change, then save
    session = {"id": next_id(sessions), "player_id": player["id"], "game_id": game["id"],
               "started_on": (today or date.today()).isoformat(), "ended_on": None,
               "cost": game["cost_per_play"],                         # copied: price may change later
               "score": None, "status": "active"}
    sessions.append(session)
    save_data(PLAYERS_FILE, players)
    save_data(SESSIONS_FILE, sessions)
    return session                                                    # 5 · reply 201


@app.post("/sessions/{session_id}/end", response_model=SessionOut)
def end_session(session_id: int, body: SessionEnd, x_role: Optional[str] = Header(None),
                today: Optional[date] = None):
    check_role(x_role, ["player", "staff"])
    session = find_session(session_id)
    if session["status"] != "active":                                 # R7
        raise HTTPException(409, "This session has already ended")
    day = today or date.today()
    if day < date.fromisoformat(session["started_on"]):               # R7
        raise HTTPException(400, "A session cannot end before it started")
    session["status"] = "completed"
    session["score"] = body.score
    session["ended_on"] = day.isoformat()
    save_data(SESSIONS_FILE, sessions)
    return session


@app.get("/sessions", response_model=List[SessionOut])
def list_sessions(status: Optional[SessionStatus] = None,
                  game_id: Optional[int] = Query(None, gt=0),
                  x_role: Optional[str] = Header(None)):
    check_role(x_role, ["staff", "manager"])
    result = []
    for s in sessions:
        if status is not None and s["status"] != status:
            continue
        if game_id is not None and s["game_id"] != game_id:
            continue
        result.append(s)
    return result
# └── end M6 ────────────────────────────────────────────────────────────


# ┌── M1 · Report ───────────────────────────────────────────────────────
@app.get("/stats", response_model=StatsOut)
def stats(x_role: Optional[str] = Header(None), today: Optional[date] = None):
    check_role(x_role, ["manager"])
    day = (today or date.today()).isoformat()
    plays_per_game = {}
    for s in sessions:
        plays_per_game[s["game_id"]] = plays_per_game.get(s["game_id"], 0) + 1
    most_played = None
    if plays_per_game:
        most_played = max(sorted(plays_per_game), key=plays_per_game.get)   # a tie goes to the lower id
    scores = [s["score"] for s in sessions if s["status"] == "completed"]
    return {
        "total_games": len(games),
        "games_in_maintenance": sum(1 for g in games if g["status"] == "maintenance"),
        "total_players": len(players),
        "active_sessions": sum(1 for s in sessions if s["status"] == "active"),
        "completed_sessions": len(scores),
        "revenue": sum(s["cost"] for s in sessions),
        "money_recharged": sum(r["amount"] for r in recharges),
        "money_on_cards": sum(p["balance"] for p in players),
        "most_played_game_id": most_played,
        "top_score": max(scores) if scores else None,
        "plays_today": sum(1 for s in sessions if s["started_on"] == day),
    }
# └── end M1 ────────────────────────────────────────────────────────────
