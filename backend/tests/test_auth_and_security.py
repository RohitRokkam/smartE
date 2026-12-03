from app.core.security import hash_password, sanitize_text, verify_password
from tests.conftest import login_headers


def test_password_hashing_and_sanitization():
    hashed = hash_password("StrongPass99!")
    assert hashed != "StrongPass99!"
    assert verify_password("StrongPass99!", hashed) is True
    assert verify_password("wrong", hashed) is False
    assert sanitize_text("<script>alert(1)</script>Smart AC  ") == "alert(1)Smart AC"


def test_register_login_and_forgot_reset_flow(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "full_name": "Taylor Reed",
            "password": "MyPassword123!",
            "account_type": "household",
            "organization_name": "Reed Residence",
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["user"]["email"] == "newuser@example.com"
    assert data["user"]["role_name"] == "household_user"
    assert "access_token" in data

    # Duplicate email blocked
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "full_name": "Taylor Reed",
            "password": "MyPassword123!",
            "account_type": "household",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Forgot + reset password flow
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "newuser@example.com"})
    assert forgot.status_code == 200
    reset_token = forgot.json()["dev_reset_token"]
    assert reset_token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "UpdatedPass456!"},
    )
    assert reset.status_code == 200

    # Login with new password succeeds
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "UpdatedPass456!"},
    )
    assert new_login.status_code == 200


def test_protected_routes_require_jwt(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/analytics/dashboard").status_code == 401
    headers = login_headers(client, "home@example.com")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "home@example.com"


def test_rate_limiter_and_audit_logs(client):
    from app.core.rate_limit import RateLimitMiddleware
    from fastapi import FastAPI

    limiter = RateLimitMiddleware(FastAPI(), max_requests=2, window_seconds=60)
    assert limiter.check_limit("10.0.0.1")[0] is True
    assert limiter.check_limit("10.0.0.1")[0] is True
    allowed, retry_after = limiter.check_limit("10.0.0.1")
    assert allowed is False
    assert retry_after >= 1

    admin_headers = login_headers(client, "admin@apextech.example.com")
    logs_res = client.get("/api/v1/settings/audit-logs", headers=admin_headers)
    assert logs_res.status_code == 200
    assert len(logs_res.json()) >= 1
