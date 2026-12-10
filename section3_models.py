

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


