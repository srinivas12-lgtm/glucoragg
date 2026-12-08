import json
import math
import os
import subprocess
import threading
from typing import Any, Dict, List, Optional, Tuple

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
DEFAULT_TFT_PATH = os.path.join(ARTIFACTS_DIR, "best-tft.ckpt")
WORKER_SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "tft_worker.py")

# Isolated Python environment containing pytorch-forecasting + numpy 2.x + sklearn 1.6.1
BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ISOLATED_PYTHON_WIN = os.path.join(BACKEND_ROOT, ".venv_type1_tft", "Scripts", "python.exe")
ISOLATED_PYTHON_NIX = os.path.join(BACKEND_ROOT, ".venv_type1_tft", "bin", "python")


class Type1TFTInference:
    """
    Type 1 Diabetes Temporal Fusion Transformer (PyTorch Forecasting) inference wrapper.
    Executes real model inference via the isolated `.venv_type1_tft` worker process
    (keeping the main backend environment untouched) and validates 48-step inputs and
    4-step inverse-normalized outputs.
    """

    MIN_ENCODER_LENGTH_1H = 4
    MAX_ENCODER_LENGTH_1H = 12
    MIN_ENCODER_LENGTH_2H = 8
    MAX_ENCODER_LENGTH_2H = 24
    REQUIRED_ENCODER_LENGTH = 4
    SUPPORTED_PREDICTION_LENGTH = 4
    SUPPORTED_HORIZON_MINUTES = 60

    def __init__(self, artifact_path: str = DEFAULT_TFT_PATH):
        self.artifact_path = artifact_path
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen] = None
        self._inproc_bundle: Any = None
        self.is_available: bool = False
        self.unavailable_reason: Optional[str] = None
        self.worker_python: Optional[str] = self._find_worker_python()
        self.metadata: Dict[str, Any] = {
            "artifact_path": artifact_path,
            "artifact_exists": os.path.exists(artifact_path),
            "required_encoder_length": self.REQUIRED_ENCODER_LENGTH,
            "max_prediction_length": self.SUPPORTED_PREDICTION_LENGTH,
            "worker_python": self.worker_python,
        }
        self._start_worker()

    @staticmethod
    def _find_worker_python() -> Optional[str]:
        if os.path.exists(ISOLATED_PYTHON_WIN):
            return ISOLATED_PYTHON_WIN
        if os.path.exists(ISOLATED_PYTHON_NIX):
            return ISOLATED_PYTHON_NIX
        return None

    def _start_worker(self) -> None:
        if not os.path.exists(self.artifact_path):
            self.is_available = False
            self.unavailable_reason = f"TFT artifact not found at {self.artifact_path}"
            return

        # 1. Try in-process pytorch_forecasting first (e.g., Linux/Render container)
        try:
            import pytorch_forecasting  # noqa: F401
            from app.ml.type1.tft_worker import load_tft_bundle
            self._inproc_bundle = load_tft_bundle(self.artifact_path)
            self.is_available = True
            self.unavailable_reason = None
            return
        except Exception:
            self._inproc_bundle = None

        # 2. Fall back to isolated .venv_type1_tft worker (local Windows env)
        if not self.worker_python or not os.path.exists(WORKER_SCRIPT_PATH):
            self.is_available = False
            self.unavailable_reason = (
                "PyTorch Forecasting is not installed in this runtime and isolated .venv_type1_tft was not found."
            )
            return

        try:
            proc = subprocess.Popen(
                [self.worker_python, WORKER_SCRIPT_PATH, self.artifact_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
            ready_line = proc.stdout.readline() if proc.stdout else ""
            if not ready_line:
                err_out = proc.stderr.read() if proc.stderr else "No output from TFT worker."
                proc.kill()
                self.is_available = False
                self.unavailable_reason = f"TFT worker failed to start: {err_out.strip()}"
                return

            ready_msg = json.loads(ready_line)
            if not ready_msg.get("ready"):
                proc.kill()
                self.is_available = False
                self.unavailable_reason = f"TFT worker load error: {ready_msg.get('error')}"
                return

            self._proc = proc
            self.is_available = True
            self.unavailable_reason = None
        except Exception as exc:
            self.is_available = False
            self.unavailable_reason = f"Failed to start Type 1 TFT worker ({type(exc).__name__}): {exc}"

    def validate_input(
        self,
        history: List[float],
        duration_hours: Optional[int] = None,
    ) -> Tuple[bool, Optional[str]]:
        min_len = self.MIN_ENCODER_LENGTH_2H if duration_hours == 2 else self.MIN_ENCODER_LENGTH_1H
        if not history or len(history) < min_len:
            return (
                False,
                f"Insufficient historical readings for Type 1 TFT: need at least {min_len}, got {len(history) if history else 0}.",
            )
        for v in history:
            if v is None or not math.isfinite(float(v)) or float(v) < 20.0 or float(v) > 600.0:
                return False, f"Invalid glucose reading in history: {v}"
        return True, None

    def predict(
        self,
        history: List[float],
        horizon_minutes: int = 60,
        timestamps: Optional[List[str]] = None,
        static_features: Optional[Dict[str, Any]] = None,
        duration_hours: Optional[int] = None,
    ) -> Dict[str, Any]:
        valid, err = self.validate_input(history, duration_hours=duration_hours)
        if not valid:
            return {"status": "unavailable", "reason": err, "predictions": []}

        max_len = (
            self.MAX_ENCODER_LENGTH_2H
            if duration_hours == 2
            else self.MAX_ENCODER_LENGTH_1H
            if duration_hours == 1
            else self.MAX_ENCODER_LENGTH_2H
        )
        seq = [float(v) for v in history[-max_len:]]

        with self._lock:
            if self._inproc_bundle is not None:
                from app.ml.type1.tft_worker import run_inference
                model, dp, enc_len, pred_len, default_pid = self._inproc_bundle
                return run_inference(
                    model,
                    dp,
                    enc_len,
                    pred_len,
                    default_pid,
                    {
                        "history": seq,
                        "timestamps": timestamps or [],
                        "duration_hours": duration_hours,
                        "horizon_minutes": min(int(horizon_minutes), self.SUPPORTED_HORIZON_MINUTES),
                        "static_features": static_features or {},
                    },
                )

            if self._proc is None or self._proc.poll() is not None:
                self._start_worker()
            if not self.is_available or self._proc is None or not self._proc.stdin or not self._proc.stdout:
                return {
                    "status": "unavailable",
                    "reason": self.unavailable_reason or "Type 1 TFT worker is unavailable.",
                    "predictions": [],
                }

            try:
                req = {
                    "history": seq,
                    "timestamps": timestamps or [],
                    "duration_hours": duration_hours,
                    "horizon_minutes": min(int(horizon_minutes), self.SUPPORTED_HORIZON_MINUTES),
                    "static_features": static_features or {},
                }
                self._proc.stdin.write(json.dumps(req) + "\n")
                self._proc.stdin.flush()
                resp_line = self._proc.stdout.readline()
                if not resp_line:
                    self.is_available = False
                    self.unavailable_reason = "Type 1 TFT worker closed unexpectedly."
                    return {"status": "unavailable", "reason": self.unavailable_reason, "predictions": []}
                return json.loads(resp_line)
            except Exception as exc:
                return {
                    "status": "unavailable",
                    "reason": f"Type 1 TFT inference failed ({type(exc).__name__}): {exc}",
                    "predictions": [],
                }
