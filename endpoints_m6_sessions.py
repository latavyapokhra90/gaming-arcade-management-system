#@ endpoints_m6_sessions.py · owner M6 (Play Engine)
#@ 3 endpoints: start a game, end a game, list sessions
#@ This is one piece of main.py; it does not run on its own.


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


