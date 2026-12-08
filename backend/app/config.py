import os
import json
from typing import List, Union
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = Field(default="sqlite:///./gluco.db")
    
    # Authentication & Security
    JWT_SECRET: str = "gluco_super_secret_jwt_key_replace_in_production_2026_x9"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    
    # CORS
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: Union[str, List[str]] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost:80",
        "http://localhost",
        "*"
    ]
    
    # Simulation & CGM
    SIMULATE_CGM_INTERVAL_SECONDS: int = 45
    DEFAULT_CGM_PROVIDER: str = "MockDexcom"
    
    # ML & Forecast
    FORECAST_DEFAULT_HORIZON_MINUTES: int = 60
    ML_MODEL_TYPE: str = "tft"  # mock, baseline, tft
    LOOKBACK_WINDOW_MINUTES: int = 120
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }
    
    def get_cors_origins(self) -> List[str]:
        if isinstance(self.CORS_ORIGINS, str):
            try:
                return json.loads(self.CORS_ORIGINS)
            except Exception:
                return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        return self.CORS_ORIGINS

settings = Settings()
