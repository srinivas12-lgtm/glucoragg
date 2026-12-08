from typing import Any, Dict
from app.schemas import normalize_diabetes_type
from app.ml.predictors import get_predictor
from app.ml.type1.tft_inference import Type1TFTInference
from app.ml.type1.lstm_inference import Type1LSTMInference
from app.ml.type2.lstm_inference import Type2LSTMInference
from app.ml.type2.tft_inference import Type2TFTInference


class ModelRegistry:
    """
    Central diabetes-type model router.
    - type_1 -> Type 1 TFT + Type 1 LSTM (strictly isolated from Type 2)
    - type_2 -> Existing Type 2 baseline/TFT predictor pipeline
    - other / unknown -> No automatic model assignment
    """

    def __init__(self) -> None:
        self._type1_tft: Type1TFTInference | None = None
        self._type1_lstm: Type1LSTMInference | None = None
        self._type2_lstm: Type2LSTMInference | None = None
        self._type2_tft: Type2TFTInference | None = None

    def get_type1_tft(self) -> Type1TFTInference:
        if self._type1_tft is None:
            self._type1_tft = Type1TFTInference()
        return self._type1_tft

    def get_type1_lstm(self) -> Type1LSTMInference:
        if self._type1_lstm is None:
            self._type1_lstm = Type1LSTMInference()
        return self._type1_lstm

    def get_type2_lstm(self) -> Type2LSTMInference:
        if self._type2_lstm is None:
            self._type2_lstm = Type2LSTMInference()
        return self._type2_lstm

    def get_type2_tft(self) -> Type2TFTInference:
        if self._type2_tft is None:
            self._type2_tft = Type2TFTInference()
        return self._type2_tft

    def get_type2_predictor(self):
        return get_predictor("baseline")

    def get_availability(self, diabetes_type: str) -> Dict[str, Any]:
        dtype = normalize_diabetes_type(diabetes_type)

        if dtype == "type_1":
            tft = self.get_type1_tft()
            lstm = self.get_type1_lstm()
            return {
                "diabetes_type": "type_1",
                "routing": "type_1_models",
                "models": {
                    "tft": {
                        "status": "available" if tft.is_available else "unavailable",
                        "reason": tft.unavailable_reason,
                        "artifact": tft.artifact_path,
                    },
                    "lstm": {
                        "status": "available" if lstm.is_available else "unavailable",
                        "reason": lstm.unavailable_reason,
                        "scaler_loaded": lstm.is_scaler_loaded,
                    },
                },
            }

        if dtype == "type_2":
            t2_tft = self.get_type2_tft()
            t2_lstm = self.get_type2_lstm()
            return {
                "diabetes_type": "type_2",
                "routing": "type_2_models",
                "models": {
                    "type2_tft": {
                        "status": "available" if t2_tft.is_available else "unavailable",
                        "reason": t2_tft.unavailable_reason,
                    },
                    "type2_lstm": {
                        "status": "available" if t2_lstm.is_available else "unavailable",
                        "reason": t2_lstm.unavailable_reason,
                    },
                    "type2_baseline": {
                        "status": "available",
                        "reason": None,
                    },
                },
            }

        return {
            "diabetes_type": dtype if dtype in ("other", "unknown") else "unknown",
            "routing": "none",
            "models": {},
            "reason": "No automatic prediction model is assigned for 'other' or 'unknown' diabetes types.",
        }


model_registry = ModelRegistry()
