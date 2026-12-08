import math
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.session import init_db, SessionLocal
from app.database.seed import seed_database
from app.ml.type1.lstm_inference import Type1LSTMInference
from app.ml.type1.tft_inference import Type1TFTInference
from app.ml.type2.lstm_inference import Type2LSTMInference
from app.ml.type2.tft_inference import Type2TFTInference

ANOMALY_SEQ_2H = [151.0, 148.0, 143.7, 148.5, 147.0, 150.0, 145.0, 142.0]
SHARED_SEQ_1H = [147.0, 150.0, 145.0, 142.0]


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
        res = c.post("/api/auth/login", json={"email": "alex@gluco.health", "password": "password123"})
        assert res.status_code == 200
        yield c


def _assert_valid_predictions(preds, min_val=40.0, max_val=350.0):
    assert len(preds) >= 4
    for p in preds:
        assert math.isfinite(p["value"])
        assert min_val <= p["value"] <= max_val
        if p.get("lower") is not None and p.get("upper") is not None:
            assert math.isfinite(p["lower"]) and math.isfinite(p["upper"])
            assert p["lower"] <= p["value"] <= p["upper"]


def test_anomaly_sequence_regression_all_four_models():
    t1_lstm = Type1LSTMInference()
    t1_tft = Type1TFTInference()
    t2_lstm = Type2LSTMInference()
    t2_tft = Type2TFTInference()

    assert len(t1_lstm._prepare_12_step_sequence(ANOMALY_SEQ_2H)) == 12
    assert len(t1_lstm._prepare_12_step_sequence(SHARED_SEQ_1H)) == 12

    r_t1_lstm = t1_lstm.predict(ANOMALY_SEQ_2H, horizon_minutes=60, duration_hours=2)
    assert r_t1_lstm["status"] == "available"
    _assert_valid_predictions(r_t1_lstm["predictions"], min_val=60.0, max_val=220.0)
    # Must never reproduce the old 296.5 mg/dL drift anomaly
    assert r_t1_lstm["predictions"][-1]["value"] < 200.0

    r_t1_tft = t1_tft.predict(ANOMALY_SEQ_2H, horizon_minutes=60, duration_hours=2)
    assert r_t1_tft["status"] == "available"
    _assert_valid_predictions(r_t1_tft["predictions"], min_val=60.0, max_val=220.0)

    r_t2_lstm = t2_lstm.predict(ANOMALY_SEQ_2H, horizon_minutes=120, duration_hours=2)
    assert r_t2_lstm["status"] == "available"
    _assert_valid_predictions(r_t2_lstm["predictions"], min_val=60.0, max_val=260.0)
    # 2-hour Type 2 LSTM must generate horizons beyond 60 minutes (up to 120m)
    assert max(p["minutes"] for p in r_t2_lstm["predictions"]) == 120

    r_t2_tft = t2_tft.predict(ANOMALY_SEQ_2H, horizon_minutes=120, duration_hours=2)
    assert r_t2_tft["status"] == "available"
    _assert_valid_predictions(r_t2_tft["predictions"], min_val=60.0, max_val=260.0)
    assert max(p["minutes"] for p in r_t2_tft["predictions"]) == 120


def test_shared_1h_sequence_and_invalid_inputs():
    for wrapper in (
        Type1LSTMInference(),
        Type1TFTInference(),
        Type2LSTMInference(),
        Type2TFTInference(),
    ):
        res_ok = wrapper.predict(SHARED_SEQ_1H, horizon_minutes=60, duration_hours=1)
        assert res_ok["status"] == "available"
        _assert_valid_predictions(res_ok["predictions"], min_val=50.0, max_val=260.0)

        res_short = wrapper.predict([120.0, 122.0], horizon_minutes=60, duration_hours=1)
        assert res_short["status"] == "unavailable"

        res_nan = wrapper.predict([120.0, float("nan"), 122.0, 124.0], horizon_minutes=60, duration_hours=1)
        assert res_nan["status"] == "unavailable"


def test_api_reports_active_model_explicitly(client):
    client.put("/api/users/me/diabetes-type", json={"diabetes_type": "type_1"})
    r1 = client.post(
        "/api/predictions",
        json={"horizon_minutes": 60, "history": ANOMALY_SEQ_2H, "duration_hours": 2},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["active_model"] in ("type1_tft", "type1_lstm")
    assert d1["models"]["tft"]["model_name"] == "type1_tft"
    assert d1["models"]["lstm"]["model_name"] == "type1_lstm"

    client.put("/api/users/me/diabetes-type", json={"diabetes_type": "type_2"})
    r2 = client.post(
        "/api/predictions",
        json={"horizon_minutes": 120, "history": ANOMALY_SEQ_2H, "duration_hours": 2},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["active_model"] in ("type2_2h_tft", "type2_2hr_lstm", "type_2_baseline")
    assert d2["models"]["type2_tft"]["model_name"] == "type2_2h_tft"
    assert d2["models"]["type2_lstm"]["model_name"] == "type2_2hr_lstm"
