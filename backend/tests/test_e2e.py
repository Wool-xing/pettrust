"""pettrust E2E tests — auth, hospitals, prices, pets, disputes, dashboard, health."""
import pytest


@pytest.mark.anyio
async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.anyio
async def test_register_and_login(client):
    r = await client.post("/auth/register", json={"phone": "13900000001", "password": "test1234", "full_name": "测试"})
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    token = data["access_token"]

    r2 = await client.post("/auth/login", json={"phone": "13900000001", "password": "test1234"})
    assert r2.status_code == 200


@pytest.mark.anyio
async def test_login_invalid(client):
    r = await client.post("/auth/login", json={"phone": "13900000001", "password": "wrongpassword"})
    assert r.status_code == 401


@pytest.mark.anyio
async def test_hospitals_list(client, auth_headers):
    r = await client.get("/hospitals/", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    assert "total" in data


@pytest.mark.anyio
async def test_hospitals_search_by_city(client, auth_headers):
    r = await client.get("/hospitals/?city=北京", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    for h in data["items"]:
        assert "北京" in h["city"] or h["city"] == "北京"


@pytest.mark.anyio
async def test_hospitals_search_by_keyword(client, auth_headers):
    r = await client.get("/hospitals/?keyword=瑞鹏", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    assert "total" in data


@pytest.mark.anyio
async def test_hospitals_get_detail(client, auth_headers):
    r = await client.get("/hospitals/?page_size=1", headers=auth_headers)
    items = r.json()["items"]
    if items:
        r2 = await client.get(f"/hospitals/{items[0]['id']}", headers=auth_headers)
        assert r2.status_code == 200
        assert r2.json()["name"] == items[0]["name"]


@pytest.mark.anyio
async def test_hospitals_get_404(client, auth_headers):
    r = await client.get("/hospitals/nonexistent-id", headers=auth_headers)
    assert r.status_code == 404


@pytest.mark.anyio
async def test_prices_search(client, auth_headers):
    r = await client.get("/prices/search?procedure=体检&species=猫&city=北京", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    if data["items"]:
        assert "stats" in data


@pytest.mark.anyio
async def test_prices_compare(client, auth_headers):
    r = await client.get("/hospitals/?page_size=2", headers=auth_headers)
    ids = [h["id"] for h in r.json()["items"]]
    if len(ids) >= 2:
        r2 = await client.get(f"/prices/compare?ids={ids[0]},{ids[1]}&procedure=体检&species=猫", headers=auth_headers)
        assert r2.status_code == 200


@pytest.mark.anyio
async def test_pets_crud(client):
    r = await client.post("/auth/register", json={"phone": "13900000002", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r2 = await client.post("/pets/", json={"name": "咪咪", "species": "猫", "breed": "英短"}, headers=headers)
    assert r2.status_code == 201
    pet_id = r2.json()["id"]

    r3 = await client.get("/pets/", headers=headers)
    assert r3.status_code == 200
    assert r3.json()["total"] >= 1

    r4 = await client.delete(f"/pets/{pet_id}", headers=headers)
    assert r4.status_code == 200


@pytest.mark.anyio
async def test_disputes_crud(client):
    r = await client.post("/auth/register", json={"phone": "13900000003", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r2 = await client.post("/disputes/", json={
        "hospital_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        "procedure_name": "绝育手术",
        "charged_amount": 2000.00,
        "description": "收费过高，怀疑乱收费",
    }, headers=headers)
    assert r2.status_code == 201
    data = r2.json()
    assert "ai_assessment" in data
    dis_id = data["id"]

    r3 = await client.get("/disputes/", headers=headers)
    assert r3.status_code == 200

    r4 = await client.get(f"/disputes/{dis_id}", headers=headers)
    assert r4.status_code == 200


@pytest.mark.anyio
async def test_dashboard(client):
    r = await client.post("/auth/register", json={"phone": "13900000004", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r = await client.get("/dashboard/", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "hospital_count" in data
    assert "price_record_count" in data
    assert isinstance(data["hospital_count"], int)
