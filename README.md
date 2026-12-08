# GLUCO — Intelligent Glucose Monitoring & Forecasting Platform

> *"Predict today. Live brighter tomorrow."*

GLUCO is a production-grade full-stack continuous glucose monitoring (CGM) and multi-horizon forecasting platform. It pairs an editorial/brutalist healthcare aesthetic with a research-aligned time-series forecasting architecture (inspired by Temporal Fusion Transformers), real-time WebSocket CGM streaming, an AI Glucose Coach, alert and insight engines, and comprehensive user logging.

---

## Visual Design & Architecture

GLUCO faithfully implements the 12 screens from the design specification:
1. **01 Splash**: Brand typography, tilted sticker ("SMALL CHOICES BIG DAYS"), and the signature blue organic character.
2. **02 Onboarding**: Step 01/03, "KNOW AHEAD, LIVE FREER.", feature overview cards.
3. **03 Connect CGM**: CGM sensor-to-phone Bluetooth transmission visual, mock provider list (Dexcom, FreeStyle Libre, Other via xDrip).
4. **04 Home / Dashboard**: "GOOD MORNING ALEX !" pill, neon lime CURRENT GLUCOSE hero card (128 mg/dL, IN RANGE), relaxing marshmallow character card ("STABLE Right on track! 🔥"), and 60-minute prediction trajectory.
5. **05 Forecast**: Multi-zone chart (Pink High >180, Lime Target 70-180, Blue Low <70), 30m / 60m / Custom horizons, quantile prediction intervals, and clinical trend recommendations.
6. **06 Insights**: Trends, Patterns, Lifestyle categorization, meal/sleep/activity patterns, and the neon lime "KNOW YOUR PATTERNS. DO BETTER." banner.
7. **07 Alerts**: Categorized alerts (Predicted High, Back in Range, Low Glucose) with visual badges and read acknowledgment.
8. **08 Log Meals & Activity**: Tabs for Meals, Activities, Notes, recent entries with food thumbnails, and an interactive "Add Entry +" modal.
9. **09 AI Coach**: AI companion conversational interface with tailored lifestyle suggestions and medical disclaimer.
10. **10 Learn / Education**: Categorized knowledge cards (Basics, Nutrition, Lifestyle) with an integrated rich article reader modal.
11. **11 Profile**: Mascot avatar, editable profile parameters (Age 24, Type 1, 68 kg, 170 cm), and system preferences.
12. **12 Settings**: Live unit switcher (`mg/dL` <-> `mmol/L`), forecast horizon selector, theme controls (Light, Dark, Colorful), language, logout, and "GOOD DATA BRIGHTER DAYS" sticker.

---

## Monorepo Architecture

```
gluco/
├── frontend/                     # React + TypeScript + Vite + Tailwind CSS
│   ├── src/
│   │   ├── api/                  # Typed client and service layer
│   │   ├── components/           # MobileFrame, BottomNav, Characters, Badges
│   │   ├── pages/                # 12 Screens matching design specification
│   │   ├── store/                # AuthContext & GlucoContext (WebSocket & units)
│   │   ├── types/                # Strict domain TypeScript interfaces
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
│
├── backend/                      # Python FastAPI + SQLAlchemy ORM + Pydantic v2
│   ├── app/
│   │   ├── api/                  # 12 Modular API routers
│   │   ├── database/             # SQLAlchemy engine & comprehensive seed data
│   │   ├── models/               # 16 Relational tables
│   │   ├── schemas/              # Pydantic v2 request/response schemas
│   │   ├── services/             # Auth, CGM, Glucose, Forecast, Alert, Insight, Coach, Education
│   │   ├── ml/                   # BaseGlucosePredictor, MockPredictor, BaselinePredictor, TFTPredictor
│   │   ├── config.py
│   │   └── main.py               # Lifespan, WebSocket /ws/glucose, CORS, routers
│   ├── tests/                    # Pytest test suite
│   ├── requirements.txt
│   └── Dockerfile
│
├── ml/                           # Research-aligned ML Pipeline
│   ├── training/                 # Preprocessing, sliding window dataset creation, train.py
│   ├── evaluation/               # MAE, RMSE, MAPE, Clarke Error Grid Analysis
│   ├── models/                   # TemporalFusionGlucosePredictor PyTorch module
│   ├── inference/                # Production predictor wrapper
│   └── adapters.py               # OhioT1DM & ShanghaiDM dataset adapters
│
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Machine Learning & Forecasting Engine

- **Lookback Window**: 120 minutes (24 steps of 5-minute sampling).
- **Forecast Horizons**: 15m, 30m, 45m, 60m multi-horizon projections.
- **Quantile Regression**: Pinball loss for $q_{10}$, $q_{50}$ (median), and $q_{90}$ prediction intervals.
- **Architectural Hierarchy**:
  - `BaseGlucosePredictor`: Clean interface for multi-horizon forecasting and confidence intervals.
  - `MockPredictor`: Calibrated benchmark matching exact reference values.
  - `BaselinePredictor`: Autoregressive exponential smoothing with momentum damping.
  - `TFTPredictor`: Temporal Fusion Transformer-inspired neural network with Gated Residual Networks (GRN), multi-head self-attention, and demographic feature fusion.
  - `ml/training/train.py`: Autonomous training script generating checkpoint weights (`tft_checkpoint.pth`).
  - `ml/evaluation/metrics.py`: Clinical metrics including MAE, RMSE, MAPE, and Clarke Error Grid zones.

---

## Quick Start

### Option 1: Docker Compose (Full Stack)

```bash
cd gluco
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend Swagger: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

---

### Option 2: Local Development

#### 1. Backend:
```bash
cd gluco/backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
- API Documentation: `http://localhost:8000/docs`

#### 2. Frontend:
```bash
cd gluco/frontend
npm install
npm run dev
```
- Web Application: `http://localhost:5173`

---

## Pre-Seeded Demo User

- **Email**: `alex@gluco.health`
- **Password**: `password123`
- **Current Reading**: 128 mg/dL (Stable, In Range)
- **Profile**: Alex, Age 24, Type 1 Diabetes, 68 kg, 170 cm

---

## Running Automated Tests

```bash
cd gluco/backend
python -m pytest tests/test_api.py -v
```
All 10 integration and unit tests cover authentication, current glucose, forecast intervals, alerts, meal logging, AI coach advice, and education content.

---

## Disclaimers

GLUCO is an intelligent software demonstration. Continuous glucose values are generated via realistic physiological simulation. Predictions and coach suggestions are provided for educational and demonstrative purposes only and do not constitute medical advice or insulin dosage calculation.
