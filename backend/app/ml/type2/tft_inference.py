import json
import math
import os
import subprocess
import threading
from typing import Any, Dict, List, Optional, Tuple

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
DEFAULT_1H_PATH = os.path.join(ARTIFACTS_DIR, "tft-1h-best.ckpt")
DEFAULT_2H_PATH = os.path.join(ARTIFACTS_DIR, "tft-2h-best.ckpt")
WORKER_SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "tft_worker.py")

BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ISOLATED_PYTHON_WIN = os.path.join(BACKEND_ROOT, ".venv_type1_tft", "Scripts", "python.exe")
ISOLATED_PYTHON_NIX = os.path.join(BACKEND_ROOT, ".venv_type1_tft", "bin", "python")


class Type2TFTInference:
    """
    Type 2 Diabetes 1-Hour and 2-Hour Temporal Fusion Transformer inference wrapper.
    Loads `tft-1h-best.ckpt` (min=4, max=12) and `tft-2h-best.ckpt` (min=8, max=24),
    running in-process when `pytorch_forecasting` is installed or via `.venv_type1_tft`.
    """

    MIN_ENCODER_LENGTH_1H = 4
    MAX_ENCODER_LENGTH_1H = 12
    MIN_ENCODER_LENGTH_2H = 8
    MAX_ENCODER_LENGTH_2H = 24

    def __init__(
        self,
        path_1h: str = DEFAULT_1H_PATH,
        path_2h: str = DEFAULT_2H_PATH,
    ):
        self.path_1h = path_1h
        self.path_2h = path_2h
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen] = None
        self._inproc_bundle: Any = None
        self.is_available: bool = False
        self.unavailable_reason: Optional[str] = None
        self.worker_python: Optional[str] = self._find_worker_python()
        self._start_worker()

    @staticmethod
    def _find_worker_python() -> Optional[str]:
        if os.path.exists(ISOLATED_PYTHON_WIN):
            return ISOLATED_PYTHON_WIN
        if os.path.exists(ISOLATED_PYTHON_NIX):
            return ISOLATED_PYTHON_NIX
        return None

    def _start_worker(self) -> None:
        for path, label in [
            (self.path_1h, "Type 2 1h TFT"),
            (self.path_2h, "Type 2 2h TFT"),
        ]:
            if not os.path.exists(path):
                self.is_available = False
                self.unavailable_reason = f"{label} artifact not found at {path}"
                return

        try:
            import pytorch_forecasting  # noqa: F401
            from app.ml.type2.tft_worker import load_type2_tft_bundle
            self._inproc_bundle = load_type2_tft_bundle(self.path_1h, self.path_2h)
            self.is_available = True
            self.unavailable_reason = None
            return
        except Exception:
            self._inproc_bundle = None

        if not self.worker_python or not os.path.exists(WORKER_SCRIPT_PATH):
            self.is_available = False
            self.unavailable_reason = (
                "PyTorch Forecasting is not installed in this runtime and isolated .venv_type1_tft was not found."
            )
            return

        try:
            proc = subprocess.Popen(
                [self.worker_python, WORKER_SCRIPT_PATH, self.path_1h, self.path_2h],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
            ready_line = proc.stdout.readline() if proc.stdout else ""
            if not ready_line:
                err_out = proc.stderr.read() if proc.stderr else "No output from Type 2 TFT worker."
                proc.kill()
                self.is_available = False
                self.unavailable_reason = f"Type 2 TFT worker failed to start: {err_out.strip()}"
                return

            ready_msg = json.loads(ready_line)
            if not ready_msg.get("ready"):
                proc.kill()
                self.is_available = False
                self.unavailable_reason = f"Type 2 TFT worker load error: {ready_msg.get('error')}"
                return

            self._proc = proc
            self.is_available = True
            self.unavailable_reason = None
        except Exception as exc:
            self.is_available = False
            self.unavailable_reason = f"Failed to start Type 2 TFT worker ({type(exc).__name__}): {exc}"

    def validate_input(
        self,
        history: List[float],
        duration_hours: Optional[int] = None,
    ) -> Tuple[bool, Optional[str]]:
        min_len = self.MIN_ENCODER_LENGTH_2H if duration_hours == 2 else self.MIN_ENCODER_LENGTH_1H
        if not history or len(history) < min_len:
            return (
                False,
                f"Insufficient historical readings for Type 2 TFT: need at least {min_len}, got {len(history) if history else 0}.",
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
        if not self.is_available:
            return {
                "status": "unavailable",
                "reason": self.unavailable_reason or "Type 2 TFT model is unavailable.",
                "predictions": [],
            }

        valid, err = self.validate_input(history, duration_hours=duration_hours)
        if not valid:
            return {"status": "unavailable", "reason": err, "predictions": []}

        payload = {
            "history": [float(v) for v in history],
            "horizon_minutes": int(horizon_minutes),
            "timestamps": timestamps or [],
            "static_features": static_features or {},
            "duration_hours": duration_hours,
        }

        if self._inproc_bundle is not None:
            from app.ml.type2.tft_worker import run_inference
            with self._lock:
                return run_inference(self._inproc_bundle, payload)

        with self._lock:
            if not self._proc or self._proc.poll() is not None:
                self._start_worker()
                if not self.is_available or not self._proc:
                    return {
                        "status": "unavailable",
                        "reason": self.unavailable_reason or "Type 2 TFT worker is not running.",
                        "predictions": [],
                    }
            try:
                assert self._proc.stdin is not None and self._proc.stdout is not None
                self._proc.stdin.write(json.dumps(payload) + "\n")
                self._proc.stdin.flush()
                resp_line = self._proc.stdout.readline()
                if not resp_line:
                    return {
                        "status": "unavailable",
                        "reason": "Type 2 TFT worker closed unexpectedly.",
                        "predictions": [],
                    }
                return json.loads(resp_line)
            except Exception as exc:
                return {
                    "status": "unavailable",
                    "reason": f"Type 2 TFT inference error ({type(exc).__name__}): {exc}",
                    "predictions": [],
                }
