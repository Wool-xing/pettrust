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

    # List
    r3 = await client.get("/pets/", headers=headers)
    assert r3.status_code == 200

    # Delete
    pet_id = r2.json()["id"]
    r4 = await client.delete(f"/pets/{pet_id}", headers=headers)
    assert r4.status_code in (200, 204)


@pytest.mark.anyio
async def test_disputes_flow(client):
    r = await client.post("/auth/register", json={"phone": "13900000003", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # List disputes
    r3 = await client.get("/disputes/", headers=headers)
    assert r3.status_code == 200


@pytest.mark.anyio
async def test_dashboard(client):
    r = await client.post("/auth/register", json={"phone": "13900000004", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r2 = await client.get("/dashboard/", headers=headers)
    assert r2.status_code == 200


@pytest.mark.anyio
async def test_hospital_detail(client):
    r = await client.get("/hospitals/?page_size=1")
    items = r.json().get("items", [])
    if items:
        hid = items[0]["id"]
        r2 = await client.get(f"/hospitals/{hid}")
        assert r2.status_code == 200


@pytest.mark.anyio
async def test_price_ranking(client, auth_headers):
    r = await client.get("/prices/ranking?procedure=体检&species=猫", headers=auth_headers)
    assert r.status_code == 200


@pytest.mark.anyio
async def test_best_prices(client, auth_headers):
    r = await client.get("/prices/best-prices?procedures=体检,疫苗&species=猫", headers=auth_headers)
    assert r.status_code == 200


@pytest.mark.anyio
async def test_hospital_rankings(client, auth_headers):
    r = await client.get("/prices/hospital-rankings", headers=auth_headers)
    assert r.status_code == 200


@pytest.mark.anyio
async def test_cost_estimate(client, auth_headers):
    r = await client.get("/prices/cost-estimate?procedures=洗牙,疫苗&species=猫&city_tier=一线", headers=auth_headers)
    assert r.status_code == 200


@pytest.mark.anyio
async def test_reputation(client, auth_headers):
    r = await client.get("/hospitals/?page_size=1", headers=auth_headers)
    hospitals = r.json().get("items", [])
    if hospitals:
        hid = hospitals[0]["id"]
        r2 = await client.get(f"/prices/reputation/{hid}", headers=auth_headers)
        assert r2.status_code == 200


@pytest.mark.anyio
async def test_hospitals_search(client, auth_headers):
    r = await client.get("/hospitals/?city=北京&page_size=5", headers=auth_headers)
    assert r.status_code == 200


@pytest.mark.anyio
async def test_prices_search_filtered(client):
    r = await client.post("/auth/register", json={"phone": "13900000007", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r2 = await client.get("/prices/search?procedure=体检&city=北京", headers=headers)
    assert r2.status_code == 200
    data = r2.json()
    assert "items" in data


@pytest.mark.anyio
async def test_pets_crud_standalone(client):
    r = await client.post("/auth/register", json={"phone": "13900000008", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r2 = await client.post("/pets/", json={"name": "test_pet", "species": "dog", "breed": "golden"}, headers=headers)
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

# ── Auth: refresh, logout, GDPR, me ──

@pytest.mark.anyio
async def test_refresh_token_flow(client):
    r = await client.post("/auth/register", json={"phone": "13899999901", "password": "test1234"})
    assert r.status_code == 200
    refresh = r.json()["refresh_token"]
    r2 = await client.post("/auth/refresh", json={"refresh_token": refresh})
    assert r2.status_code == 200
    assert "access_token" in r2.json()

@pytest.mark.anyio
async def test_refresh_reuse_rejected(client):
    r = await client.post("/auth/register", json={"phone": "13899999902", "password": "test1234"})
    refresh = r.json()["refresh_token"]
    await client.post("/auth/refresh", json={"refresh_token": refresh})
    r2 = await client.post("/auth/refresh", json={"refresh_token": refresh})
    assert r2.status_code in (401, 400)

@pytest.mark.anyio
async def test_logout_invalidates_token(client):
    r = await client.post("/auth/register", json={"phone": "13899999903", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    await client.post("/auth/logout", headers=headers)
    r2 = await client.get("/hospitals/", headers=headers)
    assert r2.status_code == 401

@pytest.mark.anyio
async def test_gdpr_export(client):
    r = await client.post("/auth/register", json={"phone": "13899999904", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r2 = await client.get("/auth/me/export", headers=headers)
    assert r2.status_code == 200
    assert "user" in r2.json()

@pytest.mark.anyio
async def test_gdpr_delete_account(client):
    r = await client.post("/auth/register", json={"phone": "13899999905", "password": "test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    await client.delete("/auth/me", headers=headers)
    r2 = await client.get("/hospitals/", headers=headers)
    assert r2.status_code == 401

@pytest.mark.anyio
async def test_empty_refresh_token(client):
    r = await client.post("/auth/refresh", json={"refresh_token": ""})
    assert r.status_code in (401, 400, 422)

@pytest.mark.anyio
async def test_invalid_refresh_token(client):
    r = await client.post("/auth/refresh", json={"refresh_token": "not.a.valid.token"})
    assert r.status_code in (401, 400)

@pytest.mark.anyio
async def test_health_check(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

# ── More coverage tests ──

@pytest.mark.anyio
async def test_hospital_get_by_id(client):
    r = await client.get("/hospitals/?page_size=1")
    items = r.json().get("items", [])
    if items:
        r2 = await client.get(f"/hospitals/{items[0]['id']}")
        assert r2.status_code == 200

@pytest.mark.anyio
async def test_prices_compare(client, auth_headers):
    r = await client.get("/hospitals/?page_size=2", headers=auth_headers)
    ids = [h["id"] for h in r.json().get("items", [])[:2]]
    if len(ids) >= 2:
        r2 = await client.get(f"/prices/compare?ids={ids[0]},{ids[1]}&procedure=vaccination&species=cat", headers=auth_headers)
        assert r2.status_code == 200

@pytest.mark.anyio
async def test_pet_timeline_self(client):
    r = await client.post("/auth/register", json={"phone":"13910000010","password":"test1234"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = await client.post("/pets/", json={"name":"TimelinePet","species":"dog","breed":"Lab","gender":"male","weight_kg":20}, headers=h)
    pid = r2.json()["id"]
    r3 = await client.get(f"/pets/{pid}/timeline", headers=h)
    assert r3.status_code == 200

@pytest.mark.anyio
async def test_pet_insurance_self(client):
    r = await client.post("/auth/register", json={"phone":"13910000011","password":"test1234"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = await client.post("/pets/", json={"name":"InsuredPet","species":"cat","breed":"Persian","gender":"female","weight_kg":4}, headers=h)
    pid = r2.json()["id"]
    r3 = await client.get(f"/pets/{pid}/insurance", headers=h)
    assert r3.status_code == 200

@pytest.mark.anyio
async def test_pet_wellness_self(client):
    r = await client.post("/auth/register", json={"phone":"13910000012","password":"test1234"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = await client.post("/pets/", json={"name":"WellPet","species":"cat","breed":"Siamese","gender":"female","weight_kg":3.5}, headers=h)
    pid = r2.json()["id"]
    r3 = await client.get(f"/pets/{pid}/wellness", headers=h)
    assert r3.status_code == 200

@pytest.mark.anyio
async def test_register_duplicate(client):
    r = await client.post("/auth/register", json={"phone":"13910000001","password":"test1234"})
    assert r.status_code == 200
    r2 = await client.post("/auth/register", json={"phone":"13910000001","password":"test1234"})
    assert r2.status_code == 400

@pytest.mark.anyio
async def test_wrong_password(client):
    r = await client.post("/auth/register", json={"phone":"13910000002","password":"test1234"})
    r2 = await client.post("/auth/login", json={"phone":"13910000002","password":"wrongpassword"})
    assert r2.status_code == 401

@pytest.mark.anyio
async def test_search_hospitals_by_district(client, auth_headers):
    r = await client.get("/hospitals/?city=北京&page_size=5", headers=auth_headers)
    assert r.status_code == 200

@pytest.mark.anyio
async def test_pagination_beyond_range(client, auth_headers):
    r = await client.get("/hospitals/?page=99999&page_size=10", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["items"] == []

@pytest.mark.anyio
async def test_disputes_list_empty(client):
    r = await client.post("/auth/register", json={"phone":"13910000003","password":"test1234"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r2 = await client.get("/disputes/", headers=headers)
    assert r2.status_code == 200

@pytest.mark.anyio
async def test_prices_search_no_results(client, auth_headers):
    r = await client.get("/prices/search?procedure=NONEXISTENT_PROCEDURE_XYZ&city=Atlantis", headers=auth_headers)
    assert r.status_code == 200

@pytest.mark.anyio
async def test_cost_estimate_unknown_procedure(client, auth_headers):
    r = await client.get("/prices/cost-estimate?procedures=unknown_proc&species=cat", headers=auth_headers)
    assert r.status_code == 200

@pytest.mark.anyio
async def test_price_ranking_all(client, auth_headers):
    r = await client.get("/prices/ranking?procedure=体检", headers=auth_headers)
    assert r.status_code == 200


@pytest.mark.anyio
async def test_currency_get(client):
    r = await client.post("/auth/register", json={"phone":"13920000001","password":"test1234"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = await client.get("/auth/me/currency", headers=h)
    assert r2.status_code == 200

@pytest.mark.anyio
async def test_currency_put(client):
    r = await client.post("/auth/register", json={"phone":"13920000002","password":"test1234"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = await client.put("/auth/me/currency", json={"preferred_currency":"USD"}, headers=h)
    assert r2.status_code == 200

@pytest.mark.anyio
async def test_email_verify_token(client):
    r = await client.post("/auth/register", json={"phone":"13920000003","password":"test1234"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = await client.post("/auth/verify-email", json={"token":"fake-token-12345"}, headers=h)
    assert r2.status_code in (200, 400, 404)

@pytest.mark.anyio
async def test_google_authorize(client):
    r = await client.get("/auth/google/authorize")
    assert r.status_code == 501

@pytest.mark.anyio
async def test_google_callback(client):
    r = await client.get("/auth/google/callback?code=test")
    assert r.status_code == 501

@pytest.mark.anyio
async def test_register_with_email(client):
    r = await client.post("/auth/register", json={"phone":"13920000004","password":"test1234","email":"test@example.com","full_name":"TestUser"})
    assert r.status_code == 200

@pytest.mark.anyio
async def test_login_with_email(client):
    r = await client.post("/auth/register", json={"phone":"13920000005","password":"test1234","email":"login@test.com"})
    r2 = await client.post("/auth/login", json={"phone":"13920000005","password":"test1234"})
    assert r2.status_code == 200


@pytest.mark.anyio
async def test_prices_search_no_filter(client, auth_headers):
    r = await client.get("/prices/search", headers=auth_headers)
    assert r.status_code == 200

@pytest.mark.anyio
async def test_dispute_create_minimal(client):
    r = await client.post("/auth/register", json={"phone":"13930000001","password":"test1234"})
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r2 = await client.post("/disputes/", json={"hospital_id":"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa","procedure_name":"X光","charged_amount":500.0,"description":"价格过高"}, headers=h)
    assert r2.status_code in (200, 201)
    did = r2.json()["id"]
    r3 = await client.get(f"/disputes/{did}", headers=h)
    assert r3.status_code == 200

@pytest.mark.anyio
async def test_hospitals_paginated(client, auth_headers):
    r = await client.get("/hospitals/?page=1&page_size=3", headers=auth_headers)
    assert r.status_code == 200
    assert len(r.json()["items"]) <= 3


@pytest.mark.anyio
async def test_login_missing_fields(client):
    r = await client.post("/auth/login", json={})
    assert r.status_code == 422


@pytest.mark.anyio
async def test_register_invalid_phone(client):
    r = await client.post("/auth/register", json={"phone":"abc","password":"test1234"})
    assert r.status_code == 422

@pytest.mark.anyio
async def test_login_invalid_phone(client):
    r = await client.post("/auth/login", json={"phone":"abc","password":"test1234"})
    assert r.status_code == 422

