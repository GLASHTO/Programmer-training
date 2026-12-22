from fastapi import APIRouter

from app.api.v1 import auth, games, leaderboard, rooms, tasks, teams, users

router = APIRouter()

for module in (auth, users, teams, tasks, games, leaderboard, rooms):
    router.include_router(module.router)
