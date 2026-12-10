#@ endpoints_m3_floor.py . owner M3 (Floor Manager)
#@ 2 endpoints: move a machine's status, delete a machine
#@ This is one piece of main.py; it does not run on its own. M1 joins all the
#@ pieces with assemble.py. Lines starting with #@ are removed when joining.
# --- M3 . Floor manager -------------------------------------------------------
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
# ---end M3 --------------------------------------------------------------


