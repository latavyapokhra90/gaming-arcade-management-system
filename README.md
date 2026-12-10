# Gaming Arcade Management System

An API that runs a game arcade: players top up a play card at the counter and swipe it at machines to play.
Staff run the counter and the floor; the manager controls the machines and watches the business report.

## Run it

Clone this repository (or download main.py, check_arcade.py and requirements.txt into one folder), then:

```
python -m venv venv
venv\Scripts\activate          # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
uvicorn main:app --reload        # then open http://127.0.0.1:8000/docs
```

**Clean start:** stop the server (Ctrl+C), delete `games.json`, `players.json`, `sessions.json` and `recharges.json`
(and any `*.bad` files), start it again. The files come back with the starter data.

**Automatic check:** with the server running from a clean start, run `python check_arcade.py` in a second terminal
(`requests` is in requirements.txt). Keep `check_arcade.py` in the same folder as `main.py`.
Part 1 runs on its own. Part 2 (rows 12 and 44) asks you to restart the server twice and press Enter; type `s` to skip it.

## Roles (header `X-Role`)

| Role | May do |
|---|---|
| anyone (no header) | GET /health, GET /games, GET /games/{id} |
| player | see a card; start and end a game |
| staff | everything a player may do + register and list players, recharge cards and see the recharge history, list sessions, change a machine's status (working, maintenance, retired) |
| manager | add and delete machines; change a machine's status; register, list and see players; close cards; recharge and see the recharge history; list sessions; GET /stats |

No header, or an unknown role → **401**. A known role that may not do this → **403**.
The manager cannot start or end a game.

## Models

Game, Player, the link model **Session** (Player ↔ Game; `SessionIn`, `SessionEnd`, `SessionOut` in main.py),
and **Recharge** (a saved record of every top-up).

## Limits (constants and `Field` limits in main.py)

| What | Allowed |
|---|---|
| One top-up | ₹100 – ₹5000 (`MIN_RECHARGE`, `MAX_RECHARGE`) |
| Card balance | at most ₹10,000 (`MAX_BALANCE`) |
| Bonus | 10% on top-ups of ₹1000 or more (`BONUS_PERCENT`, `BONUS_FROM`) |
| Game cost per play | ₹10 – ₹500 |
| Game name | 2 – 40 characters |
| Game min_age | 0 – 18 |
| Game category | racing, shooter, sports, rhythm, classic, vr |
| Player name | 2 – 60 characters |
| Player age | 3 – 100 |
| Phone | 10 digits, starting with 6, 7, 8 or 9 |
| Score | 0 – 1,000,000 |

A value outside these limits → **422**.

## Rules (all limits are constants in section 1 of main.py)

| # | Not allowed when… | Code |
|---|---|---|
| R1 | starting a game on a machine that is not working | 409 |
| R2 | the player is younger than the game's min_age | 409 |
| R3 | the player already has an active session | 409 |
| R4 | the machine already has an active session | 409 |
| R5 | the card balance is less than the game's cost | 409 |
| R6 | a recharge (plus bonus) would take the card above MAX_BALANCE (₹10,000) | 409 |
| R7 | ending a session that has already ended (409), or on a day before it started (400) | 409 / 400 |
| R8 | a status move outside ALLOWED_GAME_MOVES; changing or deleting a machine in use; closing a card that is playing or has money on it | 409 |
| R9 | a duplicate phone number or game name (names ignore case and outer spaces) | 409 |

Allowed status moves (`ALLOWED_GAME_MOVES`): working → maintenance or retired; maintenance → working or retired.
Retired is final.

The price is copied into each session when it starts; every successful top-up is saved as a Recharge record.

## Decisions we made

- Money is whole rupees; the bonus rounds down (`//`).
- There are no refunds: revenue is the cost of every session.
- `?today=YYYY-MM-DD` on POST /sessions, POST /sessions/{id}/end, POST /players/{id}/recharge and GET /stats pretends it is another day.
- A refused top-up creates no Recharge record; the bonus is not counted in `money_recharged`.
- A damaged data file (not JSON, or JSON that is not a list) is kept as `<name>.json.bad` and that file starts again from the starter data.
- On /stats, a tie for the most-played game goes to the lower game id.

## Endpoints

| Method and path | Who | Owner |
|---|---|---|
| GET /health | anyone | M1 |
| GET /games · GET /games/{id} | anyone | M2 |
| POST /games | manager | M2 |
| PATCH /games/{id}/status | staff, manager | M3 |
| DELETE /games/{id} | manager | M3 |
| POST /players · GET /players | staff, manager | M4 |
| GET /players/{id} | all roles | M4 |
| POST /players/{id}/recharge | staff, manager | M5 |
| GET /recharges | staff, manager | M5 |
| DELETE /players/{id} | manager | M5 |
| POST /sessions · POST /sessions/{id}/end | player, staff | M6 |
| GET /sessions | staff, manager | M6 |
| GET /stats | manager | M1 |

## Test checklist

Begin from a clean start: stop the server, delete the four .json files (and any .bad files), start the server, open /docs.
Run the rows in order: later rows rely on earlier ones. All rows (1–44) are also run by check_arcade.py,
along with more checks for every role, limit and filter.

### Happy path

| # | Request (role) and body | Expected |
|---|---|---|
| 1 | `GET /games (no role)` | 200; 5 games |
| 2 | `GET /games?category=racing` | 200; 1 game (Turbo Racer) |
| 3 | `POST /games (manager) {"name":"Air Hockey Pro","category":"sports","cost_per_play":30,"min_age":5}` | 201; id 6; status working |
| 4 | `POST /players (staff) {"name":"Meera Nair","phone":"9876500005","age":12}` | 201; id 5; balance 0 |
| 5 | `POST /players/5/recharge (staff) {"amount":1000}` | 201; recharge id 1; bonus 100; balance_after 1100 |
| 6 | `POST /sessions (player) {"player_id":5,"game_id":1}` | 201; id 1; cost 60; status active |
| 7 | `GET /players/5 (player)` | 200; balance 1040 |
| 8 | `POST /sessions/1/end (player) {"score":2350}` | 200; completed; score 2350 |
| 9 | `POST /sessions (player) {"player_id":3,"game_id":5}` | 201; id 2; cost 150; Kabir has 1850 |
| 10 | `GET /sessions?status=active (staff)` | 200; 1 session (id 2) |
| 11 | `GET /stats (manager)` | 200; total_games 6, games_in_maintenance 1, total_players 5, active_sessions 1, completed_sessions 1, revenue 210, money_recharged 1000, money_on_cards 3590, most_played_game_id 1, top_score 2350, plays_today 2 (if rows 6–11 run on the same day) |
| 12 | `Restart the server (keep files); GET /games; GET /sessions (staff)` | 6 games and 2 sessions, as before |

### Break it on purpose

| # | Request (role) | State needed | Expected |
|---|---|---|---|
| 13 | `POST /games, no X-Role` | any | 401 |
| 14 | `POST /games (player)` | any | 403 |
| 15 | `POST /games (manager) "cost_per_play": 0` | any | 422 |
| 16 | `POST /games (manager) "category": "puzzle"` | any | 422 |
| 17 | `POST /games (manager) "name": "turbo racer"` | game 1 exists | 409 R9 |
| 18 | `GET /games/99` | no game 99 | 404 |
| 19 | `POST /players (staff) "phone": "12345"` | any | 422 |
| 20 | `POST /players (staff) "phone": "9876500001"` | Aarav has it | 409 R9 |
| 21 | `GET /players (player)` | any | 403 |
| 22 | `POST /players/1/recharge (staff) {"amount":99}` | any | 422 (100 is the minimum) |
| 23 | `POST /players/3/recharge (staff) {"amount":5000}` | Kabir 1850 | 201; bonus 500; balance_after 7350 |
| 24 | `the same again` | Kabir 7350 | 409 R6 (12850 > 10000) |
| 25 | `POST /sessions (player) {"player_id":2,"game_id":2}` | Diya 9, needs 10 | 409 R2 |
| 26 | `POST /sessions (player) {"player_id":1,"game_id":4}` | game 4 in maintenance | 409 R1 |
| 27 | `POST /sessions (player) {"player_id":3,"game_id":1}` | Kabir on game 5 | 409 R3 |
| 28 | `POST /sessions (player) {"player_id":1,"game_id":5}` | game 5 busy | 409 R4 |
| 29 | `POST /sessions (player) {"player_id":4,"game_id":3}` | Rohan has ₹0 | 409 R5 |
| 30 | `PATCH /games/5/status (staff) {"status":"maintenance"}` | session 2 active | 409 R8 |
| 31 | `DELETE /players/3 (manager)` | Kabir playing | 409 R8 |
| 32 | `POST /sessions/2/end?today=2000-01-01 (player) {"score":10}` | session 2 active | 400 R7 |
| 33 | `POST /sessions/1/end (player) {"score":10}` | session 1 completed | 409 R7 |
| 34 | `POST /sessions/2/end (staff) {"score":900}` | session 2 active | 200; completed |
| 35 | `Diya plays game 3 five times (end each with score 0)` | Diya ₹200, cost ₹40 | each start 201, each end 200; balance exactly 0 |
| 36 | `Diya starts game 3 a sixth time` | balance 0 | 409 R5 (boundary) |
| 37 | `PATCH /games/6/status (manager) {"status":"retired"}` | game 6 working | 200 |
| 38 | `PATCH /games/6/status (manager) {"status":"working"}` | game 6 retired | 409 R8 (retired is final) |
| 39 | `DELETE /players/5 (manager)` | Meera has ₹1040 | 409 R8 (refund first) |
| 40 | `DELETE /players/4 (manager)` | Rohan: ₹0, not playing | 204 |
| 41 | `GET /sessions?status=bogus (staff)` | any | 422 |
| 42 | `GET /recharges?player_id=3 (manager)` | row 24 was refused | 200; 1 recharge (refusals aren't recorded) |
| 43 | `GET /recharges (player)` | any | 403 |
| 44 | `Write "{ broken" into games.json; restart; GET /health, GET /games` | damaged file | starts; 200; starter games; .bad kept |


## Team

| Member | Name | Roll number | Built |
|---|---|---|---|
| M1 |Latavya Pokhra|IC2026025| storage, safety, /health, /stats, integration |
| M2 |Arya Malyala|BC2026018| models, game catalogue |
| M3 |Disha Singh|IC2026015| settings, machine status, delete machine |
| M4 |Naman Sachdeva|BC2026067| helpers, check_role, player desk |
| M5 |Ishan Mittal|IC2026020| Recharge model, recharges, closing cards, test checklist |
| M6 |Tanish Agrawal|IC2026051| play sessions (start, end, list), README |

Each member's original pieces are on their branch (m1-stats-storage-lead … m6-play_sessions-testing); main.py joins them in order.
