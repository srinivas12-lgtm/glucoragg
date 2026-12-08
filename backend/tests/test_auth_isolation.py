import datetime
import uuid
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.session import init_db


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    yield


def _unique_email(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}@example.com"


def test_unauthenticated_requests_rejected():
    with TestClient(app) as anon:
        protected_gets = [
            "/api/auth/me",
            "/api/dashboard",
            "/api/glucose/current",
            "/api/glucose/history",
            "/api/predictions",
            "/api/devices",
            "/api/logs/meals",
            "/api/alerts",
            "/api/insights",
            "/api/settings",
        ]
        for path in protected_gets:
            res = anon.get(path)
            assert res.status_code == 401, f"Expected 401 for {path}, got {res.status_code}"


def test_registration_login_session_and_logout():
    email = _unique_email("auth_flow")
    password = "StrongPassword123!"

    with TestClient(app) as c:
        # 1. Register new user with Type 2 diabetes
        reg = c.post(
            "/api/auth/register",
            json={
                "full_name": "Jordan Lee",
                "email": email,
                "password": password,
                "diabetes_type": "type_2",
            },
        )
        assert reg.status_code == 201
        reg_data = reg.json()
        assert reg_data["user"]["email"] == email
        assert reg_data["user"]["full_name"] == "Jordan Lee"
        assert reg_data["user"]["diabetes_type"] == "type_2"
        assert "gluco_access_token" in c.cookies
        assert "gluco_refresh_token" in c.cookies

        # Duplicate registration fails with 400
        dup = c.post(
            "/api/auth/register",
            json={
                "full_name": "Jordan Duplicate",
                "email": email,
                "password": password,
                "diabetes_type": "type_1",
            },
        )
        assert dup.status_code == 400

        # 2. Session persists via HttpOnly cookie (/api/auth/me)
        me = c.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["email"] == email
        assert me.json()["diabetes_type"] == "type_2"

        # 3. Logout clears cookies & revokes refresh token
        out = c.post("/api/auth/logout")
        assert out.status_code == 200
        assert c.get("/api/auth/me").status_code == 401
        assert c.post("/api/auth/refresh").status_code == 401

        # 4. Wrong password rejected with 401
        bad_login = c.post(
            "/api/auth/login",
            json={"email": email, "password": "wrong-password"},
        )
        assert bad_login.status_code == 401

        # 5. Correct login restores session
        good_login = c.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert good_login.status_code == 200
        assert good_login.json()["user"]["email"] == email
        assert c.get("/api/auth/me").status_code == 200


def test_two_user_data_isolation():
    email_a = _unique_email("user_a")
    email_b = _unique_email("user_b")
    password = "IsolationPass123!"

    with TestClient(app) as client_a, TestClient(app) as client_b:
        # Register User A (Type 1) and User B (Type 2)
        res_a = client_a.post(
            "/api/auth/register",
            json={
                "full_name": "Alice Type1",
                "email": email_a,
                "password": password,
                "diabetes_type": "type_1",
            },
        )
        res_b = client_b.post(
            "/api/auth/register",
            json={
                "full_name": "Bob Type2",
                "email": email_b,
                "password": password,
                "diabetes_type": "type_2",
            },
        )
        assert res_a.status_code == 201
        assert res_b.status_code == 201
        user_a_id = res_a.json()["user"]["id"]

        # Diabetes types are isolated per user
        assert client_a.get("/api/users/me/diabetes-type").json()["diabetes_type"] == "type_1"
        assert client_b.get("/api/users/me/diabetes-type").json()["diabetes_type"] == "type_2"

        # User A creates a glucose reading, meal, activity, note, and connects a device
        ts = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5)).isoformat()
        reading_a = client_a.post(
            "/api/glucose/readings",
            json={
                "value": 168.0,
                "unit": "mg/dL",
                "timestamp": ts,
                "source": "manual",
                "context": "after_meal",
                "notes": "Alice secret reading",
            },
        )
        assert reading_a.status_code == 201
        reading_a_id = reading_a.json()["id"]

        meal_a = client_a.post(
            "/api/logs/meals",
            json={"name": "Alice Secret Pasta", "carbohydrates": 62.0, "user_id": user_a_id},
        )
        assert meal_a.status_code == 201

        dev_a = client_a.post(
            "/api/devices/connect",
            json={"provider": "Dexcom", "device_name": "Alice Dexcom G7", "serial_number": "ALICE-001"},
        )
        assert dev_a.status_code == 200
        dev_a_id = dev_a.json()["id"]

        # User B creates their own reading even if attempting to spoof user_id
        reading_b = client_b.post(
            "/api/glucose/readings",
            json={
                "value": 104.0,
                "unit": "mg/dL",
                "timestamp": ts,
                "source": "manual",
                "notes": "Bob own reading",
                "user_id": user_a_id,
            },
        )
        assert reading_b.status_code == 201

        # User B must NEVER see User A's readings, meals, or devices
        b_history = client_b.get("/api/glucose/history?range=all").json()
        b_readings = b_history["readings"] if isinstance(b_history, dict) and "readings" in b_history else b_history
        assert all(r["id"] != reading_a_id for r in b_readings)
        assert all(r["notes"] != "Alice secret reading" for r in b_readings)
        assert any(r["notes"] == "Bob own reading" for r in b_readings)

        b_meals = client_b.get("/api/logs/meals").json()
        assert all(m["name"] != "Alice Secret Pasta" for m in b_meals)

        b_devices = client_b.get("/api/devices").json()
        assert all(d["id"] != dev_a_id for d in b_devices)

        # User B cannot modify, delete, or disconnect User A's resources
        assert client_b.patch(f"/api/glucose/readings/{reading_a_id}", json={"value": 99.0}).status_code == 404
        assert client_b.delete(f"/api/glucose/readings/{reading_a_id}").status_code == 404
        assert client_b.post(f"/api/devices/disconnect/{dev_a_id}").status_code == 404
