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