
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


