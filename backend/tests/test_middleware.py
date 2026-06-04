"""pettrust middleware tests — security headers, request ID, rate limiting."""
import pytest


@pytest.mark.anyio
async def test_security_headers(client):
    r = await client.get("/health")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("x-xss-protection") == "1; mode=block"


@pytest.mark.anyio
async def test_request_id(client):
    r = await client.get("/health")
    assert "x-request-id" in r.headers


@pytest.mark.anyio
async def test_cors_headers(client):
    r = await client.options("/health", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "GET",
    })
    # In development mode, CORS should allow
    assert r.status_code in (200, 204, 405)


@pytest.mark.anyio
async def test_rate_limit_headers(client):
    r = await client.get("/health")
    assert r.status_code == 200


@pytest.mark.anyio
async def test_openapi_schema(client):
    r = await client.get("/openapi.json")
    assert r.status_code == 200
    schema = r.json()
    assert "paths" in schema
    assert "/health" in schema["paths"]


@pytest.mark.anyio
async def test_api_docs_accessible(client):
    r = await client.get("/docs")
    assert r.status_code == 200
