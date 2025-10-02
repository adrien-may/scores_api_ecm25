import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

_engine = None
_Session: async_sessionmaker[AsyncSession] | None = None

DATABASE_URL = os.getenv("SCORES_DATABASE_URL", "sqlite+aiosqlite:///./scores.db")

async def init_engine_and_session():
    global _engine, _Session
    if _engine is None:
        _engine = create_async_engine(DATABASE_URL, echo=False, future=True)
        _Session = async_sessionmaker(_engine, expire_on_commit=False)

def get_engine():
    if _engine is None:
        raise RuntimeError("Engine not initialized. Call init_engine_and_session first.")
    return _engine

@asynccontextmanager
async def get_session_cm():
    if _Session is None:
        raise RuntimeError("Session not initialized. Call init_engine_and_session first.")
    session: AsyncSession = _Session()
    try:
        yield session
    finally:
        await session.close()

async def get_session() -> AsyncGenerator[AsyncSession, None]:  # FastAPI dependency style
    async with get_session_cm() as session:
        yield session

def create_session() -> AsyncSession:
    if _Session is None:
        raise RuntimeError("Session not initialized. Call init_engine_and_session first.")
    return _Session()
