import datetime
import fitz
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.session import init_db, SessionLocal
from app.database.seed import seed_database


@pytest.fixture(scope="module", autouse=True)
def setup_db():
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


def _make_sample_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 72),
        "GLUCO REPORT\n"
        "2026-12-03 07:30 112 mg/dL fasting\n"
        "2026-12-03 12:45 148 mg/dL after_meal\n"
        "2026-12-03 22:15 265 mg/dL bedtime\n",
    )
    return doc.tobytes()


def test_manual_glucose_crud_and_duplicate_check(client):
    ts = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=3)).isoformat()

    # Invalid glucose rejected
    bad = client.post("/api/glucose/readings", json={"value": 900.0, "timestamp": ts})
    assert bad.status_code == 422

    # Add valid manual reading with context and notes
    created = client.post(
        "/api/glucose/readings",
        json={
            "value": 134.5,
            "unit": "mg/dL",
            "timestamp": ts,
            "source": "manual",
            "context": "after_meal",
            "notes": "Oatmeal test",
        },
    )
    assert created.status_code == 201
    row = created.json()
    assert row["value"] == 134.5
    assert row["context"] == "after_meal"
    assert row["notes"] == "Oatmeal test"
    rid = row["id"]

    # Duplicate timestamp rejected with 409 unless allow_duplicate=True
    dup = client.post(
        "/api/glucose/readings",
        json={"value": 136.0, "timestamp": ts, "allow_duplicate": False},
    )
    assert dup.status_code == 409

    # Edit reading
    edited = client.patch(
        f"/api/glucose/readings/{rid}",
        json={"value": 141.0, "notes": "Updated note"},
    )
    assert edited.status_code == 200
    assert edited.json()["value"] == 141.0
    assert edited.json()["notes"] == "Updated note"

    # Range filtering
    hist = client.get("/api/glucose/history?range=today")
    assert hist.status_code == 200
    assert any(r["id"] == rid for r in hist.json())

    # Delete reading
    deleted = client.delete(f"/api/glucose/readings/{rid}")
    assert deleted.status_code == 204


def test_pdf_import_valid_and_invalid(client):
    # Invalid PDF rejected cleanly
    bad = client.post(
        "/api/glucose/import-pdf",
        files={"file": ("not_a_pdf.txt", b"hello world", "text/plain")},
    )
    assert bad.status_code == 200
    assert bad.json()["status"] == "error"

    # Valid PDF extracted into preview rows
    pdf_bytes = _make_sample_pdf_bytes()
    good = client.post(
        "/api/glucose/import-pdf",
        files={"file": ("report.pdf", pdf_bytes, "application/pdf")},
    )
    assert good.status_code == 200
    data = good.json()
    assert data["status"] == "preview"
    assert len(data["readings"]) == 3
    values = [r["value"] for r in data["readings"]]
    assert 112.0 in values
    assert 148.0 in values
    assert 265.0 in values


def test_prediction_with_dynamic_12_and_24_sequences(client):
    # Type 2 supports 12-reading (1h) and 24-reading (2h) sequences directly
    client.put("/api/users/me/diabetes-type", json={"diabetes_type": "type_2"})

    seq_12 = [110.0 + i * 1.5 for i in range(12)]
    r12 = client.post("/api/predictions", json={"horizon_minutes": 60, "history": seq_12, "duration_hours": 1})
    assert r12.status_code == 200
    d12 = r12.json()
    assert d12["prediction_status"] == "available"
    assert d12["models"]["type2_tft"]["status"] == "available"
    assert len(d12["models"]["type2_tft"]["predictions"]) == 6
    assert d12["models"]["type2_lstm"]["status"] == "available"
    assert len(d12["models"]["type2_lstm"]["predictions"]) == 4

    seq_24 = [105.0 + i * 1.0 for i in range(24)]
    r24 = client.post("/api/predictions", json={"horizon_minutes": 120, "history": seq_24, "duration_hours": 2})
    assert r24.status_code == 200
    d24 = r24.json()
    assert d24["prediction_status"] == "available"
    assert d24["models"]["type2_tft"]["status"] == "available"
    assert len(d24["models"]["type2_tft"]["predictions"]) == 6
    assert d24["models"]["type2_lstm"]["status"] == "available"
    assert len(d24["models"]["type2_lstm"]["predictions"]) >= 4

    # Type 1 supports 1h (min 4, max 12) and 2h (min 8, max 24) for both LSTM and TFT
    client.put("/api/users/me/diabetes-type", json={"diabetes_type": "type_1"})
    r1_short = client.post(
        "/api/predictions",
        json={"horizon_minutes": 60, "history": [110.0, 114.0, 118.0, 122.0], "duration_hours": 1},
    )
    assert r1_short.status_code == 200
    d1_short = r1_short.json()
    assert d1_short["models"]["lstm"]["status"] == "available"
    assert len(d1_short["models"]["lstm"]["predictions"]) == 4
