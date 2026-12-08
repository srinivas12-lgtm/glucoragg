import datetime
import math
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import GlucosePrediction, GlucoseReading, Profile
from app.schemas import normalize_diabetes_type
from app.schemas.prediction import (
    EnsembleBranch,
    ModelPredictionBranch,
    ModelPredictionPoint,
    UnifiedPredictionResponse,
)
from app.ml.model_registry import model_registry
from app.services.alert_service import AlertService

SAFETY_DISCLAIMER = (
    "Predictions are model estimates, not confirmed CGM measurements. "
    "Follow your prescribed diabetes management and CGM instructions for treatment decisions."
)


class PredictionService:
    @staticmethod
    def _validate_readings(readings_asc: List[GlucoseReading]) -> Dict[str, Any]:
        if not readings_asc:
            return {
                "valid": False,
                "reason": "No historical glucose readings available.",
                "count": 0,
            }

        values: List[float] = []
        prev_ts: Optional[datetime.datetime] = None
        for r in readings_asc:
            if r.value is None or not math.isfinite(float(r.value)) or r.value < 20.0 or r.value > 600.0:
                return {
                    "valid": False,
                    "reason": f"Invalid glucose reading detected: {r.value}",
                    "count": len(readings_asc),
                }
            if r.unit and r.unit not in ("mg/dL", "mmol/L"):
                return {
                    "valid": False,
                    "reason": f"Unsupported glucose unit: {r.unit}",
                    "count": len(readings_asc),
                }
            if prev_ts is not None and r.timestamp is not None and r.timestamp < prev_ts:
                return {
                    "valid": False,
                    "reason": "Historical glucose readings are not chronologically ordered.",
                    "count": len(readings_asc),
                }
            prev_ts = r.timestamp
            val_mgdl = float(r.value) * 18.018 if r.unit == "mmol/L" else float(r.value)
            values.append(val_mgdl)

        return {
            "valid": True,
            "reason": None,
            "count": len(values),
            "values": values,
            "timestamps": [r.timestamp.isoformat() if r.timestamp else None for r in readings_asc],
            "latest_timestamp": readings_asc[-1].timestamp.isoformat() if readings_asc[-1].timestamp else None,
        }

    @staticmethod
    def generate_prediction(
        user_id: int,
        horizon_minutes: int,
        db: Session,
        history_override: Optional[List[float]] = None,
        duration_hours: Optional[int] = None,
    ) -> UnifiedPredictionResponse:
        now = datetime.datetime.now(datetime.timezone.utc)

        profile = db.query(Profile).filter(Profile.user_id == user_id).first()
        dtype = normalize_diabetes_type(profile.diabetes_type if profile else "unknown")
        if dtype not in ("type_1", "type_2", "other", "unknown"):
            dtype = "unknown"

        if history_override is not None:
            # Validate user-supplied chronological sequence directly
            if not history_override:
                validation = {"valid": False, "reason": "No historical glucose readings provided.", "count": 0}
            else:
                bad = [v for v in history_override if v is None or not math.isfinite(float(v)) or float(v) < 20.0 or float(v) > 600.0]
                if bad:
                    validation = {"valid": False, "reason": f"Invalid glucose value in sequence: {bad[0]}", "count": len(history_override)}
                else:
                    validation = {
                        "valid": True,
                        "reason": None,
                        "count": len(history_override),
                        "values": [float(v) for v in history_override],
                        "source": "manual_sequence",
                    }
            current_glucose = validation["values"][-1] if validation["valid"] else None
            trend = "stable"
            base_ts = now
        else:
            readings = (
                db.query(GlucoseReading)
                .filter(GlucoseReading.user_id == user_id)
                .order_by(desc(GlucoseReading.timestamp))
                .limit(96)
                .all()
            )
            readings_asc = list(reversed(readings))
            validation = PredictionService._validate_readings(readings_asc)
            current_glucose = validation["values"][-1] if validation["valid"] else None
            trend = readings_asc[-1].trend if readings_asc else "stable"
            base_ts = readings_asc[-1].timestamp if readings_asc and readings_asc[-1].timestamp else now

        # Case 1: Other / Unknown -> no automatic model assignment
        if dtype in ("other", "unknown"):
            return UnifiedPredictionResponse(
                diabetes_type=dtype,
                prediction_status="no_model_assigned",
                unit="mg/dL",
                current_glucose=current_glucose,
                trend=trend,
                models={},
                ensemble=EnsembleBranch(
                    status="not_configured",
                    reason="No automatic prediction model is assigned for this diabetes type.",
                    predictions=[],
                ),
                generated_at=now,
                prediction_horizon_minutes=horizon_minutes,
                disclaimer=SAFETY_DISCLAIMER,
                data_validation={k: v for k, v in validation.items() if k != "values"},
            )

        # Case 2: Insufficient or invalid historical data
        if not validation["valid"]:
            return UnifiedPredictionResponse(
                diabetes_type=dtype,
                prediction_status="unavailable",
                unit="mg/dL",
                current_glucose=current_glucose,
                trend=trend,
                models={},
                ensemble=EnsembleBranch(
                    status="unavailable",
                    reason=validation["reason"],
                    predictions=[],
                ),
                generated_at=now,
                prediction_horizon_minutes=horizon_minutes,
                disclaimer=SAFETY_DISCLAIMER,
                data_validation={k: v for k, v in validation.items() if k != "values"},
            )

        history_vals: List[float] = validation["values"]
        history_timestamps: List[str] = [
            ts for ts in (validation.get("timestamps") or []) if ts is not None
        ]

        # Case 3: Type 1 -> route exclusively to Type 1 TFT + Type 1 LSTM
        if dtype == "type_1":
            tft = model_registry.get_type1_tft()
            lstm = model_registry.get_type1_lstm()

            static_features = {
                "age": profile.age if profile else 24,
                "weight": profile.weight if profile else 68.0,
                "height": profile.height if profile else 170.0,
                "diabetes_type": "type_1",
            }

            tft_res = tft.predict(
                history_vals,
                horizon_minutes=horizon_minutes,
                timestamps=history_timestamps,
                static_features=static_features,
                duration_hours=duration_hours,
            )
            lstm_res = lstm.predict(
                history_vals,
                horizon_minutes=horizon_minutes,
                duration_hours=duration_hours,
            )

            tft_points = [
                ModelPredictionPoint(
                    minutes=p["minutes"],
                    timestamp=p.get("timestamp") or (base_ts + datetime.timedelta(minutes=p["minutes"])).isoformat(),
                    value=p["value"],
                    lower=p.get("lower"),
                    upper=p.get("upper"),
                )
                for p in tft_res.get("predictions", [])
            ]
            lstm_points = [
                ModelPredictionPoint(
                    minutes=p["minutes"],
                    timestamp=p.get("timestamp") or (base_ts + datetime.timedelta(minutes=p["minutes"])).isoformat(),
                    value=p["value"],
                    lower=p.get("lower"),
                    upper=p.get("upper"),
                )
                for p in lstm_res.get("predictions", [])
            ]

            models_out = {
                "tft": ModelPredictionBranch(
                    status=tft_res["status"],
                    reason=tft_res.get("reason"),
                    model_name=tft_res.get("model_name", "type1_tft"),
                    predictions=tft_points,
                ),
                "lstm": ModelPredictionBranch(
                    status=lstm_res["status"],
                    reason=lstm_res.get("reason"),
                    model_name=lstm_res.get("model_name", "type1_lstm"),
                    predictions=lstm_points,
                ),
            }

            avail_count = sum(1 for m in models_out.values() if m.status == "available")
            pred_status = (
                "available" if avail_count == 2 else "partial" if avail_count == 1 else "unavailable"
            )
            active_model = "type1_tft" if tft_points else ("type1_lstm" if lstm_points else None)

            if avail_count >= 1:
                primary_points = tft_points if tft_points else lstm_points
                db_pred = GlucosePrediction(
                    user_id=user_id,
                    current_value=current_glucose,
                    horizon_minutes=horizon_minutes,
                    model_type=active_model or "type1_lstm",
                    predictions_data=[pt.model_dump() for pt in primary_points],
                    generated_at=now,
                )
                db.add(db_pred)
                db.commit()
                if primary_points and current_glucose is not None:
                    AlertService.check_and_create_alerts(
                        user_id,
                        current_glucose,
                        primary_points[-1].value,
                        db,
                        horizon_minutes=primary_points[-1].minutes,
                    )

            return UnifiedPredictionResponse(
                diabetes_type="type_1",
                prediction_status=pred_status,
                active_model=active_model,
                unit="mg/dL",
                current_glucose=current_glucose,
                trend=trend,
                models=models_out,
                ensemble=EnsembleBranch(
                    status="not_configured",
                    reason="Ensemble requires both Type 1 TFT and Type 1 LSTM models to be loaded and validated.",
                    predictions=[],
                ),
                generated_at=now,
                prediction_horizon_minutes=horizon_minutes,
                disclaimer=SAFETY_DISCLAIMER,
                data_validation={k: v for k, v in validation.items() if k not in ("values", "timestamps")},
            )

        # Case 4: Type 2 -> route to Type 2 TFT + Type 2 LSTM (1hr/2hr) with min 4/max 12 (1h) & min 8/max 24 (2h)
        min_len_t2 = 8 if duration_hours == 2 else 4
        max_len_t2 = 24 if duration_hours == 2 else (12 if duration_hours == 1 else 24)
        if len(history_vals) < min_len_t2:
            return UnifiedPredictionResponse(
                diabetes_type="type_2",
                prediction_status="unavailable",
                unit="mg/dL",
                current_glucose=current_glucose,
                trend=trend,
                models={
                    "type2_tft": ModelPredictionBranch(
                        status="unavailable",
                        reason=f"Insufficient historical readings for Type 2 model: need at least {min_len_t2}, got {len(history_vals)}.",
                        predictions=[],
                    ),
                    "type2_lstm": ModelPredictionBranch(
                        status="unavailable",
                        reason=f"Insufficient historical readings for Type 2 model: need at least {min_len_t2}, got {len(history_vals)}.",
                        predictions=[],
                    ),
                },
                ensemble=EnsembleBranch(
                    status="unavailable",
                    reason=f"Insufficient historical readings for Type 2 model: need at least {min_len_t2}, got {len(history_vals)}.",
                    predictions=[],
                ),
                generated_at=now,
                prediction_horizon_minutes=horizon_minutes,
                disclaimer=SAFETY_DISCLAIMER,
                data_validation={k: v for k, v in validation.items() if k != "values"},
            )

        static_t2 = {
            "age": profile.age if profile else 59,
            "weight": profile.weight if profile else 68.0,
            "height": profile.height if profile else 170.0,
            "diabetes_type": "type_2",
        }
        t2_tft = model_registry.get_type2_tft()
        t2_lstm = model_registry.get_type2_lstm()

        t2_tft_res = t2_tft.predict(
            history_vals[-max_len_t2:],
            horizon_minutes=horizon_minutes,
            timestamps=history_timestamps,
            static_features=static_t2,
            duration_hours=duration_hours,
        )
        t2_lstm_res = t2_lstm.predict(
            history_vals[-max_len_t2:],
            horizon_minutes=horizon_minutes,
            timestamps=history_timestamps,
            static_features=static_t2,
            duration_hours=duration_hours,
        )

        t2_tft_points = [
            ModelPredictionPoint(
                minutes=p["minutes"],
                timestamp=(base_ts + datetime.timedelta(minutes=p["minutes"])).isoformat(),
                value=p["value"],
                lower=p.get("lower"),
                upper=p.get("upper"),
            )
            for p in t2_tft_res.get("predictions", [])
        ]
        t2_lstm_points = [
            ModelPredictionPoint(
                minutes=p["minutes"],
                timestamp=(base_ts + datetime.timedelta(minutes=p["minutes"])).isoformat(),
                value=p["value"],
                lower=p.get("lower"),
                upper=p.get("upper"),
            )
            for p in t2_lstm_res.get("predictions", [])
        ]

        models_dict: Dict[str, ModelPredictionBranch] = {
            "type2_tft": ModelPredictionBranch(
                status=t2_tft_res["status"],
                reason=t2_tft_res.get("reason"),
                model_name=t2_tft_res.get("model_name", "type2_tft"),
                predictions=t2_tft_points,
            ),
            "type2_lstm": ModelPredictionBranch(
                status=t2_lstm_res["status"],
                reason=t2_lstm_res.get("reason"),
                model_name=t2_lstm_res.get("model_name", "type2_lstm"),
                predictions=t2_lstm_points,
            ),
        }

        if t2_tft_points:
            t2_points = t2_tft_points
            branch_name = "type2_tft"
            model_label = t2_tft_res.get("model_variant", "type2_tft")
        elif t2_lstm_points:
            t2_points = t2_lstm_points
            branch_name = "type2_lstm"
            model_label = t2_lstm_res.get("model_variant", "type2_lstm")
        else:
            predictor = model_registry.get_type2_predictor()
            raw_preds = predictor.predict(
                history_vals[-max_len_t2:],
                horizon_minutes=horizon_minutes,
                static_features=static_t2,
            )
            t2_points = [
                ModelPredictionPoint(
                    minutes=p["minutes"],
                    timestamp=(base_ts + datetime.timedelta(minutes=p["minutes"])).isoformat(),
                    value=p["value"],
                    lower=p["lower"],
                    upper=p["upper"],
                )
                for p in raw_preds
            ]
            branch_name = "type2_baseline"
            model_label = "type_2_baseline"
            models_dict["type2_baseline"] = ModelPredictionBranch(
                status="available",
                reason=None,
                predictions=t2_points,
            )

        db_pred = GlucosePrediction(
            user_id=user_id,
            current_value=current_glucose,
            horizon_minutes=horizon_minutes,
            model_type=model_label,
            predictions_data=[pt.model_dump() for pt in t2_points],
            generated_at=now,
        )
        db.add(db_pred)
        db.commit()
        if t2_points and current_glucose is not None:
            AlertService.check_and_create_alerts(
                user_id,
                current_glucose,
                t2_points[-1].value,
                db,
                horizon_minutes=t2_points[-1].minutes,
            )

        return UnifiedPredictionResponse(
            diabetes_type="type_2",
            prediction_status="available",
            active_model=model_label,
            unit="mg/dL",
            current_glucose=current_glucose,
            trend=trend,
            models=models_dict,
            ensemble=EnsembleBranch(
                status="not_configured",
                reason=f"Single validated Type 2 model active ({branch_name}).",
                predictions=[],
            ),
            generated_at=now,
            prediction_horizon_minutes=horizon_minutes,
            disclaimer=SAFETY_DISCLAIMER,
            data_validation={k: v for k, v in validation.items() if k not in ("values", "timestamps")},
        )
