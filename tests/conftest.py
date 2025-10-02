import os
import pytest
from httpx import AsyncClient
try:  # httpx >=0.27
    from httpx import ASGITransport  # type: ignore
except ImportError:  # very old httpx
    ASGITransport = None  # type: ignore
from sqlalchemy.ext.asyncio import AsyncSession

from src.main import app, init_engine_and_session  # type: ignore
from src.db import get_engine, create_session, get_session_cm  # type: ignore
from src.models import Base, Score

TEST_DB_URL = "sqlite+aiosqlite:///./test_scores.db"

# Set env early (no monkeypatch needed) before event loop / fixtures
os.environ.setdefault("SCORES_DATABASE_URL", TEST_DB_URL)

@pytest.fixture(scope="session", autouse=True)
async def setup_db():
    await init_engine_and_session()
    engine = get_engine()
    async with engine.begin() as conn:  # type: ignore
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    if os.path.exists("test_scores.db"):
        os.remove("test_scores.db")

@pytest.fixture()
async def client():
    if ASGITransport is None:
        raise RuntimeError("ASGITransport not available in installed httpx version; please upgrade httpx >=0.27")
    # lifespan="on" is supported in newer httpx; fallback if unsupported
    try:
        transport = ASGITransport(app=app, lifespan="on")  # type: ignore[arg-type]
    except TypeError:  # lifespan kw not supported
        transport = ASGITransport(app=app)  # type: ignore[arg-type]
    async with AsyncClient(transport=transport, base_url="http://test") as c:  # type: ignore[arg-type]
        yield c

@pytest.fixture()
async def db_session() -> AsyncSession:  # type: ignore[return-value]
    async with get_session_cm() as session:  # type: ignore
        yield session

@pytest.fixture(autouse=True)
async def _clean_tables(db_session: AsyncSession):  # type: ignore
    from sqlalchemy import delete
    await db_session.execute(delete(Score))
    await db_session.commit()
