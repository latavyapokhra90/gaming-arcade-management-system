#@ section5_app_health.py · owner M1 (Team Lead & Integrator)
#@ start of section 5: the app object and GET /health
# ════════════════════════════════════════════════════════════════════════
# 5 · Endpoints
#     Every endpoint that changes data follows the same five steps:
#     1 role  ·  2 exists (404)  ·  3 rules (409)  ·  4 change, then save  ·  5 reply
# ════════════════════════════════════════════════════════════════════════

app = FastAPI(
    title="Gaming Arcade Management System",
    description="Send the header X-Role with player, staff or manager. "
                "Add ?today=YYYY-MM-DD where offered to pretend it is another day.",
)


# ┌── ALL · Foundation: GET /health (built together, owner M1) ─────────
@app.get("/health")
def health():
    return {"status": "ok"}
# └── end ALL ───────────────────────────────────────────────────────────


