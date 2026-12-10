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


