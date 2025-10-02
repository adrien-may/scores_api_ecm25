from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from pydantic import BaseModel, Field
from datetime import datetime
import os
from dotenv import load_dotenv

from .models import Base, Score
from .db import get_session, get_session_cm, init_engine_and_session

load_dotenv()

app = FastAPI(title="Scores API", version="0.1.0")

# CORS configuration
ALLOWED_ORIGINS = os.getenv("SCORES_CORS_ORIGINS", "*").split(",")
ALLOWED_HEADERS = ["*"]
ALLOWED_METHODS = ["*"]
ALLOW_CREDENTIALS = os.getenv("SCORES_CORS_ALLOW_CREDENTIALS", "false").lower() == "true"

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=ALLOWED_METHODS,
    allow_headers=ALLOWED_HEADERS,
    allow_credentials=ALLOW_CREDENTIALS,
)


class ScoreCreate(BaseModel):
    player: str = Field(..., min_length=1, max_length=32)
    score: int = Field(..., ge=0)
    level: int = Field(1, ge=1)


class ScoreRead(BaseModel):
    id: int
    player: str
    score: int
    level: int
    created_at: datetime

    class Config:
        from_attributes = True


@app.on_event("startup")
async def on_startup():
    await init_engine_and_session()
    # Migrations-only mode: ensure at least one table exists; if not, instruct user.
    # Use the context manager variant directly; the dependency variant (get_session) is a generator
    async with get_session_cm() as session:  # type: ignore
        result = await session.execute(select(func.count()).select_from(Score))
        # If this query fails because table is missing, raise a helpful error.
        # We intentionally catch operational errors indicating missing relation.
        try:
            _ = result.scalar()
        except Exception as e:  # broad catch to avoid importing dialect-specific errors
            raise RuntimeError(
                "Database schema not initialized. Run Alembic migrations first: 'alembic upgrade head'"
            ) from e


@app.post("/scores", response_model=ScoreRead)
async def create_score(data: ScoreCreate, session: AsyncSession = Depends(get_session)):
    score = Score(player=data.player, score=data.score, level=data.level)
    session.add(score)
    await session.commit()
    await session.refresh(score)
    return score


@app.get("/scores", response_model=list[ScoreRead])
async def list_scores(limit: int = 50, session: AsyncSession = Depends(get_session)):
    stmt = select(Score).order_by(Score.score.desc()).limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


@app.get("/scores/top/{n}", response_model=list[ScoreRead])
async def top_scores(n: int, session: AsyncSession = Depends(get_session)):
    n = min(max(n, 1), 100)
    stmt = select(Score).order_by(Score.score.desc()).limit(n)
    result = await session.execute(stmt)
    return list(result.scalars().all())


@app.get("/scores/player/{player}", response_model=list[ScoreRead])
async def player_scores(player: str, session: AsyncSession = Depends(get_session)):
    stmt = select(Score).where(Score.player == player).order_by(Score.score.desc())
    result = await session.execute(stmt)
    return list(result.scalars().all())


@app.get("/stats")
async def stats(session: AsyncSession = Depends(get_session)):
    stmt = select(
        func.count(Score.id),
        func.max(Score.score),
        func.avg(Score.score),
    )
    result = await session.execute(stmt)
    total, max_score, avg_score = result.one()
    return {
        "total_entries": total,
        "max_score": max_score or 0,
        "avg_score": float(avg_score or 0),
    }
