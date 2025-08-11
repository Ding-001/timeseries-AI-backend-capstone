import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check():
    resp = client.get("/api/v1/utils/health-check/")
    assert resp.status_code == 200


def test_openapi_json():
    resp = client.get("/api/v1/openapi.json")
    assert resp.status_code == 200
    assert resp.json()["openapi"] == "3.1.0"


def test_login_access_token_fail():
    resp = client.post("/api/v1/login/access-token")
    assert resp.status_code == 422


def test_test_token_fail():
    resp = client.post("/api/v1/login/test-token")
    assert resp.status_code in (401, 422)


def test_password_recovery_fail():
    resp = client.post("/api/v1/password-recovery/test@example.com")
    assert resp.status_code in (200, 404, 422)


def test_reset_password_fail():
    resp = client.post("/api/v1/reset-password/", json={})
    assert resp.status_code in (422, 400)


def test_password_recovery_html_content_fail():
    resp = client.post(
        "/api/v1/password-recovery-html-content/test@example.com")
    assert resp.status_code in (401, 200, 404, 422)


def test_read_users_unauth():
    resp = client.get("/api/v1/users/")
    assert resp.status_code in (401, 403)


def test_create_user_fail():
    resp = client.post("/api/v1/users/", json={})
    assert resp.status_code in (401, 422, 400, 409)


def test_read_user_me_unauth():
    resp = client.get("/api/v1/users/me")
    assert resp.status_code in (401, 403)


def test_delete_user_me_unauth():
    resp = client.delete("/api/v1/users/me")
    assert resp.status_code in (401, 403)


def test_update_user_me_unauth():
    resp = client.patch("/api/v1/users/me", json={})
    assert resp.status_code in (401, 403)


def test_update_password_me_unauth():
    resp = client.patch("/api/v1/users/me/password", json={})
    assert resp.status_code in (401, 403)


def test_register_user_fail():
    resp = client.post("/api/v1/users/signup", json={})
    assert resp.status_code in (422, 400, 409)


def test_read_user_by_id_unauth():
    resp = client.get("/api/v1/users/1")
    assert resp.status_code in (401, 403, 404)


def test_update_user_unauth():
    resp = client.patch("/api/v1/users/1", json={})
    assert resp.status_code in (401, 403, 404)


def test_delete_user_unauth():
    resp = client.delete("/api/v1/users/1")
    assert resp.status_code in (401, 403, 404)


def test_utils_test_email_fail():
    resp = client.post("/api/v1/utils/test-email/", json={})
    assert resp.status_code in (401, 422, 400)


def test_read_items_unauth():
    resp = client.get("/api/v1/items/")
    assert resp.status_code in (401, 403)


def test_create_item_unauth():
    resp = client.post("/api/v1/items/", json={})
    assert resp.status_code in (401, 403, 422)


def test_read_item_unauth():
    resp = client.get("/api/v1/items/1")
    assert resp.status_code in (401, 403, 404)


def test_update_item_unauth():
    resp = client.put("/api/v1/items/1", json={})
    assert resp.status_code in (401, 403, 404)


def test_delete_item_unauth():
    resp = client.delete("/api/v1/items/1")
    assert resp.status_code in (401, 403, 404)


def test_upload_sensor_data_fail():
    files = {
        "file": ("test.csv", "col1,col2\n1,2\n3,4", "text/csv")
    }
    resp = client.post("/api/v1/data/upload/sensor-data", files=files)
    assert resp.status_code in (200, 201, 422, 401, 403)


def test_private_create_user_fail():
    resp = client.post("/api/v1/private/users/", json={})
    assert resp.status_code in (401, 403, 422)
