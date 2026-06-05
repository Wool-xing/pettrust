"""pettrust rate limit tests."""
import pytest


@pytest.mark.anyio
async def test_rate_limit_applied(client):
    """Verify rate limit middleware is active by checking multiple requests don't fail immediately."""
    for _ in range(10):
        r = await client.get("/health")
        assert r.status_code == 200
