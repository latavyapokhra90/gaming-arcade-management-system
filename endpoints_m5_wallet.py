
# Member 5
@app.post("/players/{player_id}/recharge", status_code=201, response_model=RechargeOut)
def recharge(player_id: int, body: RechargeIn, x_role: Optional[str] = Header(None),
             today: Optional[date] = None):
    check_role(x_role, ["staff", "manager"])                          # checking role
    player = find_player(player_id)                                   # checking if the player exists
    bonus = recharge_bonus(body.amount)
    if player["balance"] + body.amount + bonus > MAX_BALANCE:         # Rule r6
        raise HTTPException(409, f"A card cannot hold more than ₹{MAX_BALANCE}")
    player["balance"] += body.amount + bonus                          
    record = {"id": next_id(recharges), "player_id": player["id"], "amount": body.amount,
              "bonus": bonus, "balance_after": player["balance"],
              "recharged_on": (today or date.today()).isoformat()}
    recharges.append(record)
    save_data(PLAYERS_FILE, players)
    save_data(RECHARGES_FILE, recharges)
    return record                                                    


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
    if active_session_of_player(player_id):                           # Rule R8
        raise HTTPException(409, "This player is playing a game right now")
    if player["balance"] > 0:                                         #Rule R8
        raise HTTPException(409, "Refund the card balance before closing the card")
    players.remove(player)
    save_data(PLAYERS_FILE, players)
    return Response(status_code=204)

# ending for member 5
