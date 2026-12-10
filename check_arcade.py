"""
check_arcade.py - automatic check for the Gaming Arcade Management System

It covers every endpoint, every rule (R1-R9), every validation limit in the
models, every filter, and the storage code (restart and damaged files).

Run it:
  1. Save this file in the same folder as main.py.
  2. Stop the server, delete games.json, players.json, sessions.json,
     recharges.json (and any *.bad files), then start the server again:
         uvicorn main:app
  3. In a second terminal:  python check_arcade.py      (needs: pip install requests)

Part 1 runs on its own. Part 2 (rows #12 and #44) asks you to restart the
server twice and press Enter; type s and Enter to skip it.

The checks run in order on the same data, so they need a clean start.
Row numbers (#1, #2, ...) are the rows of the test checklist in README.md.
Every expected value below was worked out by hand from the starter data.
"""

import os
import sys
import requests

BASE = "http://127.0.0.1:8000"   # where your server is running
DAY = "2026-12-01"               # pretend the games are played on this day (?today=)
FOLDER = os.path.dirname(os.path.abspath(__file__))   # the folder with main.py

passed = 0
failed = 0


def check(name, response, expected_status, test=None):
    """PASS if the status code is the expected one and, when a test is given,
    the test says True for the reply body (the reply, turned into Python data)."""
    global passed, failed
    ok = response.status_code == expected_status
    if ok and test is not None:
        try:
            ok = test(response.json())
        except Exception:        # the reply had a different shape than expected
            ok = False
    if ok:
        passed = passed + 1
        print("PASS " + name)
    else:
        failed = failed + 1
        print("FAIL " + name + "  (got " + str(response.status_code) +
              ", expected " + str(expected_status) + ")  " + response.text[:100])


def check_file(name, ok):
    """PASS or FAIL for something that is not a reply (a file on disk)."""
    global passed, failed
    if ok:
        passed = passed + 1
        print("PASS " + name)
    else:
        failed = failed + 1
        print("FAIL " + name)


def ids(d):
    """The ids of a list reply, in order: [1, 2, 3]."""
    return [x["id"] for x in d]


# one headers dictionary for each role
PLAYER = {"X-Role": "player"}
STAFF = {"X-Role": "staff"}
MANAGER = {"X-Role": "manager"}
TODAY = {"today": DAY}

AIR_HOCKEY = {"name": "Air Hockey Pro", "category": "sports", "cost_per_play": 30, "min_age": 5}
MEERA = {"name": "Meera Nair", "phone": "9876500005", "age": 12}

try:
    requests.get(BASE + "/health", timeout=3)
except requests.exceptions.ConnectionError:
    print("Cannot reach " + BASE + ". Start the server first: uvicorn main:app")
    sys.exit(1)


print("=========== Part 1 · every endpoint, rule and limit ===========")

# ═══════════════════════════════ Clean start ═══════════════════════════════

check("health: server is up", requests.get(BASE + "/health"), 200,
      lambda d: d == {"status": "ok"})

# Report before anything happened: no plays, so no most-played game and no top score
#   on cards 500 + 200 + 2000 + 0 = 2700
check("stats at a clean start: nothing played yet",
      requests.get(BASE + "/stats", headers=MANAGER, params=TODAY), 200,
      lambda d: d == {"total_games": 5, "games_in_maintenance": 1, "total_players": 4,
                      "active_sessions": 0, "completed_sessions": 0, "revenue": 0,
                      "money_recharged": 0, "money_on_cards": 2700,
                      "most_played_game_id": None, "top_score": None, "plays_today": 0})
check("stats without X-Role", requests.get(BASE + "/stats"), 401)
check("stats as staff", requests.get(BASE + "/stats", headers=STAFF), 403)
check("stats as player", requests.get(BASE + "/stats", headers=PLAYER), 403)


# ═══════════════════════════════ Happy path ═══════════════════════════════

# #1 Reading data: the status AND the content
check("#1 list games (no role): 5 starter games", requests.get(BASE + "/games"), 200,
      lambda d: ids(d) == [1, 2, 3, 4, 5])

# #2 and the other filters of GET /games
check("#2 games in category racing: only Turbo Racer",
      requests.get(BASE + "/games", params={"category": "racing"}), 200,
      lambda d: len(d) == 1 and d[0]["name"] == "Turbo Racer")
check("games with status maintenance: only Dance Beat",
      requests.get(BASE + "/games", params={"status": "maintenance"}), 200,
      lambda d: ids(d) == [4])
check("games with max_cost 50: Turbo Racer and Zombie Zone are left out",
      requests.get(BASE + "/games", params={"max_cost": 50}), 200,
      lambda d: ids(d) == [2, 3, 4])
check("racing games with max_cost 50: none (two filters together)",
      requests.get(BASE + "/games", params={"category": "racing", "max_cost": 50}), 200,
      lambda d: d == [])
check("games with max_cost -1", requests.get(BASE + "/games", params={"max_cost": -1}), 422)
check("games in category 'puzzle'",
      requests.get(BASE + "/games", params={"category": "puzzle"}), 422)
check("games with status 'broken'",
      requests.get(BASE + "/games", params={"status": "broken"}), 422)
check("GET /games/1: Turbo Racer, every field",
      requests.get(BASE + "/games/1"), 200,
      lambda d: d == {"id": 1, "name": "Turbo Racer", "category": "racing",
                      "cost_per_play": 60, "min_age": 8, "status": "working"})
check("GET /games/abc (not a number)", requests.get(BASE + "/games/abc"), 422)

# #3 Creating data: the status AND the new record
check("#3 add Air Hockey Pro (manager): id 6, status working",
      requests.post(BASE + "/games", json=AIR_HOCKEY, headers=MANAGER), 201,
      lambda d: d == {"id": 6, "name": "Air Hockey Pro", "category": "sports",
                      "cost_per_play": 30, "min_age": 5, "status": "working"})
check("the new game can be read back: GET /games/6",
      requests.get(BASE + "/games/6"), 200,
      lambda d: d["name"] == "Air Hockey Pro" and d["status"] == "working")
check("6 games in the list now", requests.get(BASE + "/games"), 200,
      lambda d: ids(d) == [1, 2, 3, 4, 5, 6])

# #4
check("#4 register Meera (staff): id 5, balance 0",
      requests.post(BASE + "/players", json=MEERA, headers=STAFF), 201,
      lambda d: d == {"id": 5, "name": "Meera Nair", "phone": "9876500005",
                      "age": 12, "balance": 0})
check("list players (staff): 5 players now",
      requests.get(BASE + "/players", headers=STAFF), 200,
      lambda d: ids(d) == [1, 2, 3, 4, 5])
check("players with min_balance 500 (manager): Aarav (500) and Kabir (2000)",
      requests.get(BASE + "/players", params={"min_balance": 500}, headers=MANAGER), 200,
      lambda d: ids(d) == [1, 3])
check("players with min_balance -1",
      requests.get(BASE + "/players", params={"min_balance": -1}, headers=STAFF), 422)

# #5 a calculated value: 1000 + 10% bonus (1000 is exactly where the bonus starts)
check("#5 recharge Meera 1000 (staff): bonus 100, balance_after 1100",
      requests.post(BASE + "/players/5/recharge", json={"amount": 1000},
                    headers=STAFF, params=TODAY), 201,
      lambda d: d == {"id": 1, "player_id": 5, "amount": 1000, "bonus": 100,
                      "balance_after": 1100, "recharged_on": DAY})

# #6 start a game: the price is copied into the session
check("#6 Meera starts Turbo Racer (player): session 1, cost 60, active",
      requests.post(BASE + "/sessions", json={"player_id": 5, "game_id": 1},
                    headers=PLAYER, params=TODAY), 201,
      lambda d: d == {"id": 1, "player_id": 5, "game_id": 1, "started_on": DAY,
                      "ended_on": None, "cost": 60, "score": None, "status": "active"})

# #7 Did the action change the data? Look again with a GET
check("#7 Meera's balance went down from 1100 to 1040",
      requests.get(BASE + "/players/5", headers=PLAYER), 200,
      lambda d: d["balance"] == 1040)

# #8
check("#8 end session 1 with score 2350: completed",
      requests.post(BASE + "/sessions/1/end", json={"score": 2350},
                    headers=PLAYER, params=TODAY), 200,
      lambda d: d["status"] == "completed" and d["score"] == 2350 and d["ended_on"] == DAY)

# #9
check("#9 Kabir starts Zombie Zone VR (staff): session 2, cost 150",
      requests.post(BASE + "/sessions", json={"player_id": 3, "game_id": 5},
                    headers=STAFF, params=TODAY), 201,
      lambda d: d["id"] == 2 and d["cost"] == 150 and d["status"] == "active")
check("#9 Kabir's balance went down from 2000 to 1850",
      requests.get(BASE + "/players/3", headers=MANAGER), 200,
      lambda d: d["balance"] == 1850)

# #10 and the other filters of GET /sessions
check("#10 active sessions (staff): only session 2",
      requests.get(BASE + "/sessions", params={"status": "active"}, headers=STAFF), 200,
      lambda d: ids(d) == [2])
check("completed sessions (manager): only session 1",
      requests.get(BASE + "/sessions", params={"status": "completed"}, headers=MANAGER), 200,
      lambda d: ids(d) == [1])
check("sessions on game 1: only session 1",
      requests.get(BASE + "/sessions", params={"game_id": 1}, headers=MANAGER), 200,
      lambda d: ids(d) == [1])
check("active sessions on game 1: none (two filters together)",
      requests.get(BASE + "/sessions", params={"game_id": 1, "status": "active"},
                   headers=STAFF), 200,
      lambda d: d == [])

# #11 The report: exact numbers worked out by hand
#   games 6 (game 4 in maintenance) · players 5 · sessions: 1 active, 1 completed
#   revenue 60 + 150 = 210 · recharged 1000 (bonus not counted)
#   on cards 500 + 200 + 1850 + 0 + 1040 = 3590 · games 1 and 5 played once each -> 1 (lower id)
check("#11 stats (manager): the numbers after rows 1-10",
      requests.get(BASE + "/stats", headers=MANAGER, params=TODAY), 200,
      lambda d: d == {"total_games": 6, "games_in_maintenance": 1, "total_players": 5,
                      "active_sessions": 1, "completed_sessions": 1, "revenue": 210,
                      "money_recharged": 1000, "money_on_cards": 3590,
                      "most_played_game_id": 1, "top_score": 2350, "plays_today": 2})
check("stats on another day: plays_today is 0",
      requests.get(BASE + "/stats", headers=MANAGER, params={"today": "2000-01-01"}), 200,
      lambda d: d["plays_today"] == 0 and d["revenue"] == 210)


# ═══════════════════════════ Break it on purpose ═══════════════════════════

# ---- POST /games: roles, every limit of GameIn, R9 ----
check("#13 add a game without X-Role",
      requests.post(BASE + "/games", json=AIR_HOCKEY), 401)
check("add a game with an unknown role",
      requests.post(BASE + "/games", json=AIR_HOCKEY, headers={"X-Role": "boss"}), 401)
check("#14 add a game as player",
      requests.post(BASE + "/games", json=AIR_HOCKEY, headers=PLAYER), 403)
check("add a game as staff",
      requests.post(BASE + "/games", json=AIR_HOCKEY, headers=STAFF), 403)
check("#15 add a game with cost_per_play 0 (10 is the minimum)",
      requests.post(BASE + "/games", json={"name": "Free Play", "category": "classic",
                                           "cost_per_play": 0, "min_age": 0},
                    headers=MANAGER), 422)
check("add a game with cost_per_play 501 (500 is the maximum)",
      requests.post(BASE + "/games", json={"name": "Gold Play", "category": "classic",
                                           "cost_per_play": 501, "min_age": 0},
                    headers=MANAGER), 422)
check("#16 add a game with category puzzle",
      requests.post(BASE + "/games", json={"name": "Brain Box", "category": "puzzle",
                                           "cost_per_play": 20, "min_age": 0},
                    headers=MANAGER), 422)
check("add a game with a 1-letter name (2 is the minimum)",
      requests.post(BASE + "/games", json={"name": "X", "category": "classic",
                                           "cost_per_play": 20, "min_age": 0},
                    headers=MANAGER), 422)
check("add a game with a 41-letter name (40 is the maximum)",
      requests.post(BASE + "/games", json={"name": "A" * 41, "category": "classic",
                                           "cost_per_play": 20, "min_age": 0},
                    headers=MANAGER), 422)
check("add a game with min_age 19 (18 is the maximum)",
      requests.post(BASE + "/games", json={"name": "Grown Ups", "category": "classic",
                                           "cost_per_play": 20, "min_age": 19},
                    headers=MANAGER), 422)
check("add a game with no category",
      requests.post(BASE + "/games", json={"name": "No Kind", "cost_per_play": 20},
                    headers=MANAGER), 422)
check("#17 add 'turbo racer' again (names ignore case) - R9",
      requests.post(BASE + "/games", json={"name": "turbo racer", "category": "racing",
                                           "cost_per_play": 60, "min_age": 8},
                    headers=MANAGER), 409)
check("add '  Hoop Shot  ' again (outer spaces are ignored) - R9",
      requests.post(BASE + "/games", json={"name": "  Hoop Shot  ", "category": "sports",
                                           "cost_per_play": 40, "min_age": 5},
                    headers=MANAGER), 409)
check("the refused games changed nothing: still 6 games",
      requests.get(BASE + "/games"), 200,
      lambda d: len(d) == 6)
check("#18 game 99 does not exist", requests.get(BASE + "/games/99"), 404)

# ---- POST /players, GET /players, GET /players/{id}: roles, every limit of PlayerIn, R9 ----
check("#19 register a player with phone 12345",
      requests.post(BASE + "/players", json={"name": "Test Kid", "phone": "12345", "age": 10},
                    headers=STAFF), 422)
check("register a player with a phone starting with 5",
      requests.post(BASE + "/players", json={"name": "Test Kid", "phone": "5876500009", "age": 10},
                    headers=STAFF), 422)
check("register a player aged 2 (3 is the minimum)",
      requests.post(BASE + "/players", json={"name": "Baby Kid", "phone": "9876500009", "age": 2},
                    headers=STAFF), 422)
check("register a player aged 101 (100 is the maximum)",
      requests.post(BASE + "/players", json={"name": "Old Timer", "phone": "9876500009", "age": 101},
                    headers=STAFF), 422)
check("register a player with a 1-letter name",
      requests.post(BASE + "/players", json={"name": "Z", "phone": "9876500009", "age": 20},
                    headers=STAFF), 422)
check("#20 register Aarav's phone number again - R9",
      requests.post(BASE + "/players", json={"name": "Copy Cat", "phone": "9876500001", "age": 20},
                    headers=STAFF), 409)
check("register a player as player",
      requests.post(BASE + "/players", json={"name": "Self Made", "phone": "9876500009", "age": 20},
                    headers=PLAYER), 403)
check("register a player without X-Role",
      requests.post(BASE + "/players", json={"name": "No One", "phone": "9876500009", "age": 20}), 401)
check("the refused players changed nothing: still 5 players",
      requests.get(BASE + "/players", headers=STAFF), 200,
      lambda d: len(d) == 5)
check("#21 list players as player", requests.get(BASE + "/players", headers=PLAYER), 403)
check("list players without X-Role", requests.get(BASE + "/players"), 401)
check("player 99 does not exist", requests.get(BASE + "/players/99", headers=STAFF), 404)
check("see a card without X-Role", requests.get(BASE + "/players/1"), 401)
check("see Aarav's card (manager): every field",
      requests.get(BASE + "/players/1", headers=MANAGER), 200,
      lambda d: d == {"id": 1, "name": "Aarav Sharma", "phone": "9876500001",
                      "age": 15, "balance": 500})

# ---- POST /players/{id}/recharge: limits, the bonus, R6 ----
check("#22 recharge 99 (100 is the minimum)",
      requests.post(BASE + "/players/1/recharge", json={"amount": 99}, headers=STAFF), 422)
check("recharge 5001 (5000 is the maximum)",
      requests.post(BASE + "/players/1/recharge", json={"amount": 5001}, headers=STAFF), 422)
check("recharge Aarav 100 (manager), below 1000: no bonus, balance_after 600",
      requests.post(BASE + "/players/1/recharge", json={"amount": 100}, headers=MANAGER), 201,
      lambda d: d["id"] == 2 and d["amount"] == 100 and d["bonus"] == 0
      and d["balance_after"] == 600)
check("recharge as player",
      requests.post(BASE + "/players/1/recharge", json={"amount": 500}, headers=PLAYER), 403)
check("recharge without X-Role",
      requests.post(BASE + "/players/1/recharge", json={"amount": 500}), 401)
check("recharge player 99 (does not exist)",
      requests.post(BASE + "/players/99/recharge", json={"amount": 500}, headers=STAFF), 404)
check("#23 recharge Kabir 5000: bonus 500, balance_after 1850 + 5500 = 7350",
      requests.post(BASE + "/players/3/recharge", json={"amount": 5000}, headers=STAFF), 201,
      lambda d: d["id"] == 3 and d["bonus"] == 500 and d["balance_after"] == 7350)
check("#24 the same recharge again: 7350 + 5500 = 12850 > 10000 - R6",
      requests.post(BASE + "/players/3/recharge", json={"amount": 5000}, headers=STAFF), 409)
check("#24 the refused recharge changed nothing: Kabir still 7350",
      requests.get(BASE + "/players/3", headers=STAFF), 200,
      lambda d: d["balance"] == 7350)

# ---- POST /sessions: R1 to R5, roles, limits ----
check("#25 Diya (9) starts Galaxy Blaster (10+) - R2",
      requests.post(BASE + "/sessions", json={"player_id": 2, "game_id": 2},
                    headers=PLAYER, params=TODAY), 409)
check("#26 Aarav starts Dance Beat (in maintenance) - R1",
      requests.post(BASE + "/sessions", json={"player_id": 1, "game_id": 4},
                    headers=PLAYER, params=TODAY), 409)
check("#27 Kabir starts a second game while playing - R3",
      requests.post(BASE + "/sessions", json={"player_id": 3, "game_id": 1},
                    headers=PLAYER, params=TODAY), 409)
check("#28 Aarav starts Zombie Zone while Kabir is on it - R4",
      requests.post(BASE + "/sessions", json={"player_id": 1, "game_id": 5},
                    headers=PLAYER, params=TODAY), 409)
check("#29 Rohan (balance 0) starts Hoop Shot - R5",
      requests.post(BASE + "/sessions", json={"player_id": 4, "game_id": 3},
                    headers=PLAYER, params=TODAY), 409)
check("start a game as manager",
      requests.post(BASE + "/sessions", json={"player_id": 1, "game_id": 3},
                    headers=MANAGER, params=TODAY), 403)
check("start a game without X-Role",
      requests.post(BASE + "/sessions", json={"player_id": 1, "game_id": 3}), 401)
check("start a game for player 99 (does not exist)",
      requests.post(BASE + "/sessions", json={"player_id": 99, "game_id": 3},
                    headers=PLAYER, params=TODAY), 404)
check("start a game on machine 99 (does not exist)",
      requests.post(BASE + "/sessions", json={"player_id": 1, "game_id": 99},
                    headers=PLAYER, params=TODAY), 404)
check("start a game with player_id 0",
      requests.post(BASE + "/sessions", json={"player_id": 0, "game_id": 3},
                    headers=PLAYER, params=TODAY), 422)
check("start a game with game_id 0",
      requests.post(BASE + "/sessions", json={"player_id": 1, "game_id": 0},
                    headers=PLAYER, params=TODAY), 422)
check("the refused starts changed nothing: Aarav still 600, Rohan still 0",
      requests.get(BASE + "/players", headers=STAFF), 200,
      lambda d: d[0]["balance"] == 600 and d[3]["balance"] == 0)
check("the refused starts made no session: still 2",
      requests.get(BASE + "/sessions", headers=STAFF), 200,
      lambda d: ids(d) == [1, 2])

# ---- A machine or card that is in use (R8) ----
check("#30 move Zombie Zone to maintenance while in use - R8",
      requests.patch(BASE + "/games/5/status", json={"status": "maintenance"}, headers=STAFF), 409)
check("delete Zombie Zone while in use - R8",
      requests.delete(BASE + "/games/5", headers=MANAGER), 409)
check("Zombie Zone is untouched: still there and working",
      requests.get(BASE + "/games/5"), 200,
      lambda d: d["status"] == "working")
check("#31 close Kabir's card while he is playing - R8",
      requests.delete(BASE + "/players/3", headers=MANAGER), 409)

# ---- POST /sessions/{id}/end: R7, roles, limits ----
check("#32 end session 2 on a day before it started - R7",
      requests.post(BASE + "/sessions/2/end", json={"score": 10},
                    headers=PLAYER, params={"today": "2000-01-01"}), 400)
check("#33 end session 1 again (already completed) - R7",
      requests.post(BASE + "/sessions/1/end", json={"score": 10},
                    headers=PLAYER, params=TODAY), 409)
check("end session 99 (does not exist)",
      requests.post(BASE + "/sessions/99/end", json={"score": 10},
                    headers=PLAYER, params=TODAY), 404)
check("end a game as manager",
      requests.post(BASE + "/sessions/2/end", json={"score": 10},
                    headers=MANAGER, params=TODAY), 403)
check("end a game without X-Role",
      requests.post(BASE + "/sessions/2/end", json={"score": 10}), 401)
check("end a game with score -1 (0 is the minimum)",
      requests.post(BASE + "/sessions/2/end", json={"score": -1},
                    headers=PLAYER, params=TODAY), 422)
check("end a game with score 1000001 (1000000 is the maximum)",
      requests.post(BASE + "/sessions/2/end", json={"score": 1000001},
                    headers=PLAYER, params=TODAY), 422)
check("session 2 is still active after the refused ends",
      requests.get(BASE + "/sessions", params={"status": "active"}, headers=STAFF), 200,
      lambda d: ids(d) == [2])
check("#34 end session 2 (staff) with score 900: completed",
      requests.post(BASE + "/sessions/2/end", json={"score": 900},
                    headers=STAFF, params=TODAY), 200,
      lambda d: d["status"] == "completed" and d["score"] == 900)

# Now Zombie Zone is free: working -> maintenance -> working are allowed moves
check("move Zombie Zone to maintenance now that it is free (staff)",
      requests.patch(BASE + "/games/5/status", json={"status": "maintenance"}, headers=STAFF), 200,
      lambda d: d["id"] == 5 and d["status"] == "maintenance")
check("games in maintenance: Dance Beat and Zombie Zone",
      requests.get(BASE + "/games", params={"status": "maintenance"}), 200,
      lambda d: ids(d) == [4, 5])
check("move Zombie Zone back to working (manager)",
      requests.patch(BASE + "/games/5/status", json={"status": "working"}, headers=MANAGER), 200,
      lambda d: d["status"] == "working")

# #35 the balance boundary: Diya has 200, Hoop Shot costs 40, so exactly 5 plays
for play in range(1, 6):
    r = requests.post(BASE + "/sessions", json={"player_id": 2, "game_id": 3},
                      headers=PLAYER, params=TODAY)
    check("#35 Diya plays Hoop Shot, play " + str(play) + " of 5: session " + str(play + 2)
          + ", balance left " + str(200 - 40 * play),
          r, 201, lambda d: d["id"] == play + 2 and d["cost"] == 40)
    check("#35 end play " + str(play) + " with score 0",
          requests.post(BASE + "/sessions/" + str(play + 2) + "/end", json={"score": 0},
                        headers=PLAYER, params=TODAY), 200,
          lambda d: d["status"] == "completed" and d["score"] == 0)

check("#35 Diya's balance is exactly 0",
      requests.get(BASE + "/players/2", headers=PLAYER), 200,
      lambda d: d["balance"] == 0)
check("#36 Diya starts Hoop Shot a sixth time (0 < 40) - R5",
      requests.post(BASE + "/sessions", json={"player_id": 2, "game_id": 3},
                    headers=PLAYER, params=TODAY), 409)

# R2 boundary: a player whose age is exactly min_age may play
check("add Junior Kart (manager): min_age 12, cost 20, id 7",
      requests.post(BASE + "/games", json={"name": "Junior Kart", "category": "racing",
                                           "cost_per_play": 20, "min_age": 12},
                    headers=MANAGER), 201,
      lambda d: d["id"] == 7 and d["min_age"] == 12)
check("Meera (exactly 12) starts Junior Kart (12+): allowed - R2 boundary",
      requests.post(BASE + "/sessions", json={"player_id": 5, "game_id": 7},
                    headers=PLAYER, params=TODAY), 201,
      lambda d: d["id"] == 8 and d["cost"] == 20)
check("end session 8 with score 100",
      requests.post(BASE + "/sessions/8/end", json={"score": 100},
                    headers=PLAYER, params=TODAY), 200,
      lambda d: d["status"] == "completed")
check("Meera's balance went down from 1040 to 1020",
      requests.get(BASE + "/players/5", headers=PLAYER), 200,
      lambda d: d["balance"] == 1020)

# ---- PATCH /games/{id}/status: every move in ALLOWED_GAME_MOVES, roles, limits ----
check("move Dance Beat from maintenance to working (staff)",
      requests.patch(BASE + "/games/4/status", json={"status": "working"}, headers=STAFF), 200,
      lambda d: d["id"] == 4 and d["status"] == "working")
check("move Hoop Shot from working to working (not a move) - R8",
      requests.patch(BASE + "/games/3/status", json={"status": "working"}, headers=STAFF), 409)
check("change a machine status as player",
      requests.patch(BASE + "/games/4/status", json={"status": "maintenance"}, headers=PLAYER), 403)
check("change a machine status without X-Role",
      requests.patch(BASE + "/games/4/status", json={"status": "maintenance"}), 401)
check("change the status of machine 99 (does not exist)",
      requests.patch(BASE + "/games/99/status", json={"status": "working"}, headers=STAFF), 404)
check("change a machine status to 'broken' (not a status)",
      requests.patch(BASE + "/games/4/status", json={"status": "broken"}, headers=STAFF), 422)
check("#37 retire Air Hockey Pro (manager)",
      requests.patch(BASE + "/games/6/status", json={"status": "retired"}, headers=MANAGER), 200,
      lambda d: d["status"] == "retired")
check("#38 bring Air Hockey Pro back to working (retired is final) - R8",
      requests.patch(BASE + "/games/6/status", json={"status": "working"}, headers=MANAGER), 409)
check("move Air Hockey Pro to maintenance (retired is final) - R8",
      requests.patch(BASE + "/games/6/status", json={"status": "maintenance"}, headers=STAFF), 409)
check("#38 the refused moves changed nothing: game 6 still retired",
      requests.get(BASE + "/games/6"), 200,
      lambda d: d["status"] == "retired")
check("a retired machine cannot be played - R1",
      requests.post(BASE + "/sessions", json={"player_id": 1, "game_id": 6},
                    headers=PLAYER, params=TODAY), 409)

# ---- DELETE /players/{id}: R8, roles ----
check("#39 close Meera's card (she has 1040 on it) - R8",
      requests.delete(BASE + "/players/5", headers=MANAGER), 409)
check("close a card as staff",
      requests.delete(BASE + "/players/4", headers=STAFF), 403)
check("close a card without X-Role",
      requests.delete(BASE + "/players/4"), 401)
check("close card 99 (does not exist)",
      requests.delete(BASE + "/players/99", headers=MANAGER), 404)
check("#40 close Rohan's card (0 balance, not playing)",
      requests.delete(BASE + "/players/4", headers=MANAGER), 204)
check("#40 Rohan is gone: GET /players/4",
      requests.get(BASE + "/players/4", headers=STAFF), 404)
check("#40 4 players left",
      requests.get(BASE + "/players", headers=STAFF), 200,
      lambda d: ids(d) == [1, 2, 3, 5])

# ---- DELETE /games/{id}: roles, 404, the good case ----
check("delete a machine as staff",
      requests.delete(BASE + "/games/6", headers=STAFF), 403)
check("delete a machine without X-Role",
      requests.delete(BASE + "/games/6"), 401)
check("delete machine 99 (does not exist)",
      requests.delete(BASE + "/games/99", headers=MANAGER), 404)
check("delete Air Hockey Pro (retired, never played)",
      requests.delete(BASE + "/games/6", headers=MANAGER), 204)
check("Air Hockey Pro is gone: GET /games/6",
      requests.get(BASE + "/games/6"), 404)
check("6 games left: Air Hockey Pro is not in the list",
      requests.get(BASE + "/games"), 200,
      lambda d: ids(d) == [1, 2, 3, 4, 5, 7])

# ---- GET /sessions, GET /recharges: filters, limits, roles ----
check("#41 list sessions with status 'bogus'",
      requests.get(BASE + "/sessions", params={"status": "bogus"}, headers=STAFF), 422)
check("list sessions with game_id 0",
      requests.get(BASE + "/sessions", params={"game_id": 0}, headers=STAFF), 422)
check("list sessions as player", requests.get(BASE + "/sessions", headers=PLAYER), 403)
check("list sessions without X-Role", requests.get(BASE + "/sessions"), 401)
check("no session is active any more",
      requests.get(BASE + "/sessions", params={"status": "active"}, headers=STAFF), 200,
      lambda d: d == [])
check("8 sessions in all, ids 1 to 8",
      requests.get(BASE + "/sessions", headers=MANAGER), 200,
      lambda d: ids(d) == [1, 2, 3, 4, 5, 6, 7, 8])
check("completed sessions on Hoop Shot: Diya's 5 plays",
      requests.get(BASE + "/sessions", params={"game_id": 3, "status": "completed"},
                   headers=STAFF), 200,
      lambda d: ids(d) == [3, 4, 5, 6, 7])
check("#42 Kabir's recharges (manager): 1 (the refused one is not recorded)",
      requests.get(BASE + "/recharges", params={"player_id": 3}, headers=MANAGER), 200,
      lambda d: len(d) == 1 and d[0]["amount"] == 5000 and d[0]["bonus"] == 500)
check("Diya's recharges: none",
      requests.get(BASE + "/recharges", params={"player_id": 2}, headers=STAFF), 200,
      lambda d: d == [])

# R6 boundary: a card may reach exactly MAX_BALANCE, but not one rupee more
check("recharge Kabir 2000: bonus 200, balance_after 7350 + 2200 = 9550",
      requests.post(BASE + "/players/3/recharge", json={"amount": 2000}, headers=STAFF), 201,
      lambda d: d["id"] == 4 and d["bonus"] == 200 and d["balance_after"] == 9550)
check("recharge Kabir 450: balance_after exactly 10000 - allowed (R6 boundary)",
      requests.post(BASE + "/players/3/recharge", json={"amount": 450}, headers=STAFF), 201,
      lambda d: d["id"] == 5 and d["bonus"] == 0 and d["balance_after"] == 10000)
check("recharge Kabir 100 more: 10100 > 10000 - R6",
      requests.post(BASE + "/players/3/recharge", json={"amount": 100}, headers=STAFF), 409)
check("Kabir's card holds exactly 10000",
      requests.get(BASE + "/players/3", headers=STAFF), 200,
      lambda d: d["balance"] == 10000)

check("all recharges (staff): Meera's, Aarav's, then Kabir's three",
      requests.get(BASE + "/recharges", headers=STAFF), 200,
      lambda d: ids(d) == [1, 2, 3, 4, 5] and [r["player_id"] for r in d] == [5, 1, 3, 3, 3])
check("recharges with player_id 0",
      requests.get(BASE + "/recharges", params={"player_id": 0}, headers=STAFF), 422)
check("#43 list recharges as player", requests.get(BASE + "/recharges", headers=PLAYER), 403)
check("list recharges without X-Role", requests.get(BASE + "/recharges"), 401)

# The final report: exact numbers worked out by hand
#   games 6 (1-5 and 7; game 6 deleted; game 4 working again) · players 4 (Rohan closed)
#   sessions: 0 active, 8 completed · revenue 60 + 150 + 5 x 40 + 20 = 430
#   recharged 1000 + 100 + 5000 + 2000 + 450 = 8550
#   on cards 600 + 0 + 10000 + 1020 = 11620
#   most played: game 3 (5 plays) · top score 2350 · all 8 plays on DAY
FINAL_STATS = {"total_games": 6, "games_in_maintenance": 0, "total_players": 4,
               "active_sessions": 0, "completed_sessions": 8, "revenue": 430,
               "money_recharged": 8550, "money_on_cards": 11620,
               "most_played_game_id": 3, "top_score": 2350, "plays_today": 8}
check("stats (manager): the numbers at the end of part 1",
      requests.get(BASE + "/stats", headers=MANAGER, params=TODAY), 200,
      lambda d: d == FINAL_STATS)

print("\nPart 1 · Passed: " + str(passed) + "   Failed: " + str(failed))


# ═══════════════════ Part 2 · restart and damaged files ═══════════════════

def wait_for_restart(what):
    """Ask the user to restart the server. False if they skip (or nobody is typing)."""
    print("\n" + what)
    try:
        answer = input("Press Enter when the server is running again (s + Enter to skip): ")
    except EOFError:
        return False
    if answer.strip().lower() == "s":
        return False
    try:
        requests.get(BASE + "/health", timeout=5)
    except requests.exceptions.ConnectionError:
        print("Cannot reach " + BASE + ", so part 2 is skipped.")
        return False
    return True


print("\n=========== Part 2 · restart (#12) and damaged files (#44) ===========")

if not os.path.exists(os.path.join(FOLDER, "main.py")):
    print("Skipped: save check_arcade.py in the same folder as main.py to run part 2.")
elif wait_for_restart("#12 Stop the server (Ctrl+C) and start it again. Do NOT delete the files."):

    # #12 A restart keeps everything: the same data as at the end of part 1
    #     (Dance Beat stays 'working', which is not the starter data)
    check("#12 after restart: 6 games, Dance Beat still working",
          requests.get(BASE + "/games"), 200,
          lambda d: ids(d) == [1, 2, 3, 4, 5, 7] and d[3]["status"] == "working")
    check("#12 after restart: 4 players, Kabir still 10000",
          requests.get(BASE + "/players", headers=STAFF), 200,
          lambda d: ids(d) == [1, 2, 3, 5] and d[2]["balance"] == 10000)
    check("#12 after restart: 8 sessions, all completed",
          requests.get(BASE + "/sessions", params={"status": "completed"}, headers=STAFF), 200,
          lambda d: ids(d) == [1, 2, 3, 4, 5, 6, 7, 8])
    check("#12 after restart: 5 recharges",
          requests.get(BASE + "/recharges", headers=STAFF), 200,
          lambda d: ids(d) == [1, 2, 3, 4, 5])
    check("#12 after restart: the same stats as before",
          requests.get(BASE + "/stats", headers=MANAGER, params=TODAY), 200,
          lambda d: d == FINAL_STATS)

    # #44 Damage two files: games.json is not JSON, players.json is JSON but not a list
    games_path = os.path.join(FOLDER, "games.json")
    players_path = os.path.join(FOLDER, "players.json")
    with open(games_path, "w", encoding="utf-8") as f:
        f.write("{ broken")
    with open(players_path, "w", encoding="utf-8") as f:
        f.write('{"not": "a list"}')
    print("\nThe script has written '{ broken' into games.json and a non-list into players.json.")

    if wait_for_restart("#44 Stop the server (Ctrl+C) and start it again. Do NOT delete the files."):
        check("#44 the server starts: GET /health",
              requests.get(BASE + "/health"), 200,
              lambda d: d == {"status": "ok"})
        check("#44 games.json started again: 5 starter games, Dance Beat in maintenance",
              requests.get(BASE + "/games"), 200,
              lambda d: ids(d) == [1, 2, 3, 4, 5] and d[3]["status"] == "maintenance")
        check("#44 players.json started again: 4 starter players, Kabir 2000",
              requests.get(BASE + "/players", headers=STAFF), 200,
              lambda d: ids(d) == [1, 2, 3, 4] and d[2]["balance"] == 2000)
        check("#44 the undamaged sessions.json is kept: 8 sessions",
              requests.get(BASE + "/sessions", headers=STAFF), 200,
              lambda d: len(d) == 8)
        check("#44 the undamaged recharges.json is kept: 5 recharges",
              requests.get(BASE + "/recharges", headers=STAFF), 200,
              lambda d: len(d) == 5)
        check("#44 games.json is valid JSON again",
              requests.get(BASE + "/games/1"), 200,
              lambda d: d["name"] == "Turbo Racer")
        bad_games = os.path.join(FOLDER, "games.json.bad")
        bad_players = os.path.join(FOLDER, "players.json.bad")
        check_file("#44 games.json.bad was kept with the damaged text",
                   os.path.exists(bad_games) and open(bad_games, encoding="utf-8").read() == "{ broken")
        check_file("#44 players.json.bad was kept with the damaged text",
                   os.path.exists(bad_players)
                   and open(bad_players, encoding="utf-8").read() == '{"not": "a list"}')
    else:
        print("Skipped #44. Delete the four .json files before your next run.")
else:
    print("Skipped #12 and #44: test them by hand (see README).")


print("\nPassed: " + str(passed) + "   Failed: " + str(failed))
print("Next run: stop the server, delete the four .json files and any .bad files, start again.")
sys.exit(1 if failed > 0 else 0)
