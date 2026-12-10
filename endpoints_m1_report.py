#@ endpoints_m1_report.py · owner M1 (Team Lead & Integrator)
#@ 1 endpoint: the /stats report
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
