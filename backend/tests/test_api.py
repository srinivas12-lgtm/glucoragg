import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.session import init_db, SessionLocal
from app.database.seed import seed_database

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    init_db()
    db = SessionLocal()
    seed_database(db)
    db.close()
    yield

@pytest.fixture
def client():
    with TestClient(app) as c:
        res = c.post("/api/auth/login", json={
            "email": "alex@gluco.health",
            "password": "password123"
        })
        assert res.status_code == 200
        yield c

def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "GLUCO" in data["service"]

def test_auth_login(client):
    response = client.post("/api/auth/login", json={
        "email": "alex@gluco.health",
        "password": "password123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "alex@gluco.health"

def test_dashboard_endpoint(client):
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert "current_glucose" in data
    assert "forecast_summary" in data
    assert "predicted_points" in data
    assert len(data["predicted_points"]) > 0

def test_glucose_current(client):
    response = client.get("/api/glucose/current")
    assert response.status_code == 200
    data = response.json()
    assert "value" in data
    assert "trend" in data
    assert data["unit"] == "mg/dL"

def test_forecast_endpoint(client):
    response = client.get("/api/forecast?minutes=60")
    assert response.status_code == 200
    data = response.json()
    assert data["horizon"] == 60
    assert len(data["predictions"]) >= 2
    for pt in data["predictions"]:
        assert pt["lower"] <= pt["value"] <= pt["upper"]

def test_alerts_endpoint(client):
    response = client.get("/api/alerts")
    assert response.status_code == 200
    alerts = response.json()
    assert isinstance(alerts, list)
    assert len(alerts) > 0

def test_insights_endpoint(client):
    response = client.get("/api/insights")
    assert response.status_code == 200
    insights = response.json()
    assert isinstance(insights, list)
    assert len(insights) > 0

def test_log_meal_and_fetch(client):
    new_meal = {
        "name": "Greek Yogurt Bowl",
        "portion": "1 cup",
        "carbohydrates": 18.0,
        "calories": 150.0
    }
    post_res = client.post("/api/logs/meals", json=new_meal)
    assert post_res.status_code == 201
    meal_data = post_res.json()
    assert meal_data["name"] == "Greek Yogurt Bowl"

    get_res = client.get("/api/logs/meals")
    assert get_res.status_code == 200
    meals = get_res.json()
    assert any(m["name"] == "Greek Yogurt Bowl" for m in meals)

def test_coach_message(client):
    res = client.post("/api/coach/message", json={
        "message": "Why might my glucose be rising after meals?"
    })
    assert res.status_code == 200
    data = res.json()
    assert "message" in data
    assert "suggestions" in data
    assert "Demo information only — not medical advice." in data["disclaimer"]

def test_education_articles(client):
    res = client.get("/api/education")
    assert res.status_code == 200
    articles = res.json()
    assert len(articles) >= 4
