import pytest
from sqlalchemy import select, func

from src.models import Score

# ------------------------------
# Helper
# ------------------------------
async def create_score(client, player="alice", score=100, level=1):
    resp = await client.post(
        "/scores",
        json={"player": player, "score": score, "level": level},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()

# ------------------------------
# Tests
# ------------------------------

@pytest.mark.asyncio
async def test_create_score(client):
    data = await create_score(client, "bob", 1234, 3)
    assert data["player"] == "bob"
    assert data["score"] == 1234
    assert data["level"] == 3
    assert "id" in data

@pytest.mark.asyncio
async def test_list_scores_order_desc(client):
    await create_score(client, "p1", 10)
    await create_score(client, "p2", 200)
    await create_score(client, "p3", 50)
    resp = await client.get("/scores")
    assert resp.status_code == 200
    scores = resp.json()
    values = [s["score"] for s in scores]
    assert values == sorted(values, reverse=True)

@pytest.mark.asyncio
async def test_top_scores_limit(client):
    for i in range(15):
        await create_score(client, f"p{i}", i * 10)
    resp = await client.get("/scores/top/5")
    assert resp.status_code == 200
    arr = resp.json()
    assert len(arr) == 5
    top_values = [a["score"] for a in arr]
    assert top_values == sorted(top_values, reverse=True)

@pytest.mark.asyncio
async def test_player_scores_filtered(client):
    await create_score(client, "zzz", 5)
    await create_score(client, "abc", 15)
    await create_score(client, "zzz", 25)
    resp = await client.get("/scores/player/zzz")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert all(s["player"] == "zzz" for s in data)
    assert [s["score"] for s in data] == sorted([s["score"] for s in data], reverse=True)

@pytest.mark.asyncio
async def test_stats(client):
    await create_score(client, "st1", 10)
    await create_score(client, "st2", 30)
    resp = await client.get("/stats")
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["total_entries"] >= 2
    assert stats["max_score"] >= 30
    assert stats["avg_score"] >= 0

@pytest.mark.asyncio
async def test_validation_player_length(client):
    resp = await client.post(
        "/scores",
        json={"player": "", "score": 10, "level": 1},
    )
    assert resp.status_code == 422

@pytest.mark.asyncio
async def test_validation_negative_score(client):
    resp = await client.post(
        "/scores",
        json={"player": "bob", "score": -5, "level": 1},
    )
    assert resp.status_code == 422

@pytest.mark.asyncio
async def test_save_and_fetch_consistency(client):
    created = await create_score(client, "persist", 777, 2)
    list_resp = await client.get("/scores")
    assert any(s["id"] == created["id"] for s in list_resp.json())

@pytest.mark.asyncio
async def test_limit_parameter(client):
    for i in range(60):
        await create_score(client, f"pl{i}", i)
    resp = await client.get("/scores?limit=30")
    assert resp.status_code == 200
    assert len(resp.json()) == 30

@pytest.mark.asyncio
async def test_top_n_bounds(client):
    # Seed some data so the endpoint has results to return
    scores_created = []
    for i in range(3):
        scores_created.append(await create_score(client, f"seed{i}", 10 * (i + 1)))

    # Request with n=0 should coerce to minimum 1 and thus return exactly 1 top score
    resp = await client.get("/scores/top/0")
    assert resp.status_code == 200
    arr_min = resp.json()
    assert len(arr_min) == 1, f"Expected 1 score with coerced min, got {len(arr_min)}"

    # Request an excessively large n; should be capped at 100 but since we only inserted 3, we get 3
    resp2 = await client.get("/scores/top/5000")
    assert resp2.status_code == 200
    arr_max = resp2.json()
    assert 1 <= len(arr_max) <= 3 <= 100
    # Validate ordering desc
    scores_list = [s["score"] for s in arr_max]
    assert scores_list == sorted(scores_list, reverse=True)
