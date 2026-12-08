import asyncio
import datetime
import json
import logging
from contextlib import asynccontextmanager
from typing import Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import init_db, SessionLocal
from app.database.seed import seed_database
from app.models import User, GlucoseReading, Device
from app.services.cgm_service import calculate_trend_and_status, BaseMockCGMProvider
from app.services.forecast_service import ForecastService
from app.services.alert_service import AlertService

# API Routers
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.glucose import router as glucose_router
from app.api.forecast import router as forecast_router
from app.api.alerts import router as alerts_router
from app.api.insights import router as insights_router
from app.api.logs import router as logs_router
from app.api.devices import router as devices_router
from app.api.coach import router as coach_router
from app.api.education import router as education_router
from app.api.prediction import router as prediction_router
from app.api.settings import router as settings_router
from app.api.dashboard import router as dashboard_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("gluco.main")

# WebSocket Connection Manager
class WebSocketManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        if not self.active_connections:
            return
        data_text = json.dumps(message)
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_text(data_text)
            except Exception:
                dead_connections.append(connection)
        for dc in dead_connections:
            if dc in self.active_connections:
                self.active_connections.remove(dc)

ws_manager = WebSocketManager()

# Background CGM simulation loop
async def cgm_background_simulator():
    logger.info("Starting background CGM simulator loop...")
    mock_cgm = BaseMockCGMProvider()
    
    while True:
        try:
            await asyncio.sleep(settings.SIMULATE_CGM_INTERVAL_SECONDS)
            db: Session = SessionLocal()
            try:
                # Find demo user
                user = db.query(User).filter(User.email == "alex@gluco.health").first()
                if not user:
                    continue

                # Check if device is connected
                connected_dev = db.query(Device).filter(Device.user_id == user.id, Device.is_connected == True).first()
                if not connected_dev:
                    continue

                # Get latest reading
                latest = db.query(GlucoseReading).filter(GlucoseReading.user_id == user.id).order_by(GlucoseReading.timestamp.desc()).first()
                prev_val = latest.value if latest else 128.0

                now = datetime.datetime.now(datetime.timezone.utc)
                new_pt = mock_cgm.generate_point(now, prev_val)

                reading = GlucoseReading(
                    user_id=user.id,
                    device_id=connected_dev.id,
                    value=new_pt.value,
                    unit="mg/dL",
                    timestamp=now,
                    trend=new_pt.trend,
                    status=new_pt.status,
                    source=new_pt.source
                )
                db.add(reading)
                connected_dev.last_sync_at = now
                db.commit()

                # Generate updated forecast
                forecast = ForecastService.generate_forecast(user.id, 60, db)
                predicted_60 = forecast.predictions[-1].value if forecast.predictions else None

                # Check alerts
                AlertService.check_and_create_alerts(user.id, new_pt.value, predicted_60, db)

                # Broadcast over WebSocket
                payload = {
                    "type": "GLUCOSE_UPDATE",
                    "data": {
                        "value": new_pt.value,
                        "unit": "mg/dL",
                        "trend": new_pt.trend,
                        "status": new_pt.status,
                        "timestamp": now.isoformat(),
                        "forecast": [p.model_dump() for p in forecast.predictions],
                        "summary": forecast.summary
                    }
                }
                await ws_manager.broadcast(payload)
                logger.info(f"Simulated new reading: {new_pt.value} mg/dL ({new_pt.trend})")
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in CGM background simulation: {e}")
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database and seed demo data
    logger.info("Initializing GLUCO backend...")
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    # Start CGM background simulation task
    sim_task = asyncio.create_task(cgm_background_simulator())
    yield
    # Shutdown
    sim_task.cancel()
    try:
        await sim_task
    except asyncio.CancelledError:
        pass
    logger.info("GLUCO backend shutdown complete.")


app = FastAPI(
    title="GLUCO API",
    description="Intelligent Glucose Monitoring & Forecasting Platform API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS
cors_origins = settings.get_cors_origins()
use_wildcard = "*" in cors_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[] if use_wildcard else cors_origins,
    allow_origin_regex=".*" if use_wildcard else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(glucose_router)
app.include_router(forecast_router)
app.include_router(alerts_router)
app.include_router(insights_router)
app.include_router(logs_router)
app.include_router(devices_router)
app.include_router(coach_router)
app.include_router(education_router)
app.include_router(settings_router)
app.include_router(dashboard_router)
app.include_router(prediction_router)

@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": "GLUCO Core API",
        "version": "1.0.0",
        "cgm_simulation": "active",
        "model_architecture": "TFT-Inspired Multi-Horizon Engine"
    }

@app.websocket("/ws/glucose")
async def websocket_glucose_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("action") == "ping":
                    await websocket.send_text(json.dumps({"type": "PONG", "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()}))
            except Exception:
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
