from abc import ABC, abstractmethod
import datetime
import random
import math
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

@dataclass
class CGMReading:
    value: float
    unit: str
    timestamp: datetime.datetime
    trend: str
    status: str
    source: str

class CGMProvider(ABC):
    @abstractmethod
    def connect(self, user_id: int) -> bool:
        """Initiate connection simulation to CGM provider"""
        pass

    @abstractmethod
    def disconnect(self, user_id: int) -> bool:
        """Disconnect device"""
        pass

    @abstractmethod
    def get_current_glucose(self, user_id: int, last_reading: Optional[float] = None) -> CGMReading:
        """Fetch latest reading"""
        pass

    @abstractmethod
    def get_history(self, user_id: int, hours: int = 24) -> List[CGMReading]:
        """Fetch historical readings for given timeframe"""
        pass

    @abstractmethod
    def get_device_status(self, user_id: int) -> Dict[str, Any]:
        """Fetch battery, connection state, signal status"""
        pass


def calculate_trend_and_status(current_val: float, prev_val: float, delta_minutes: float = 5.0) -> tuple[str, str]:
    if delta_minutes <= 0:
        delta_minutes = 5.0
    rate_per_min = (current_val - prev_val) / delta_minutes

    if rate_per_min > 2.0:
        trend = "rising_fast"
    elif rate_per_min > 1.0:
        trend = "rising"
    elif rate_per_min < -2.0:
        trend = "falling_fast"
    elif rate_per_min < -1.0:
        trend = "falling"
    else:
        trend = "stable"

    if current_val < 70.0:
        status = "low"
    elif current_val > 180.0:
        status = "high"
    else:
        status = "in_range"

    return trend, status


class BaseMockCGMProvider(CGMProvider):
    provider_name = "BaseMock"

    def __init__(self):
        self.connected_users = set()

    def connect(self, user_id: int) -> bool:
        self.connected_users.add(user_id)
        return True

    def disconnect(self, user_id: int) -> bool:
        if user_id in self.connected_users:
            self.connected_users.remove(user_id)
        return True

    def get_device_status(self, user_id: int) -> Dict[str, Any]:
        is_connected = user_id in self.connected_users or True
        return {
            "provider": self.provider_name,
            "is_connected": is_connected,
            "battery_level": 94,
            "signal_strength": "Excellent",
            "sensor_days_remaining": 8,
            "disclaimer": "Simulated mock CGM provider for demonstration purposes only."
        }

    def generate_point(self, timestamp: datetime.datetime, prev_val: float = 124.0) -> CGMReading:
        # Physiological circadian rhythm simulation:
        # Peak around breakfast (8-9am), lunch (12-1pm), dinner (7-8pm), lowest around 3-4am
        hour = timestamp.hour + timestamp.minute / 60.0
        circadian_base = 110.0 + 15.0 * math.sin((hour - 7.0) * math.pi / 8.0)
        
        # Soft pull towards baseline + small random drift
        pull = (circadian_base - prev_val) * 0.1
        drift = random.gauss(pull, 2.5)
        new_val = round(max(55.0, min(250.0, prev_val + drift)), 1)
        
        trend, status = calculate_trend_and_status(new_val, prev_val)
        return CGMReading(
            value=new_val,
            unit="mg/dL",
            timestamp=timestamp,
            trend=trend,
            status=status,
            source=f"mock_{self.provider_name.lower()}"
        )

    def get_current_glucose(self, user_id: int, last_reading: Optional[float] = None) -> CGMReading:
        prev_val = last_reading if last_reading is not None else 126.0
        now = datetime.datetime.now(datetime.timezone.utc)
        return self.generate_point(now, prev_val)

    def get_history(self, user_id: int, hours: int = 24) -> List[CGMReading]:
        readings = []
        now = datetime.datetime.now(datetime.timezone.utc)
        # Generate readings at 5 minute intervals backwards
        total_points = int(hours * 60 / 5)
        
        current_val = 128.0  # target close to screenshot current
        readings.append(CGMReading(
            value=current_val,
            unit="mg/dL",
            timestamp=now,
            trend="stable",
            status="in_range",
            source=f"mock_{self.provider_name.lower()}"
        ))

        # Walk backward
        val = current_val
        for i in range(1, total_points):
            pt_time = now - datetime.timedelta(minutes=i * 5)
            # reverse drift
            hour = pt_time.hour + pt_time.minute / 60.0
            base = 110.0 + 15.0 * math.sin((hour - 7.0) * math.pi / 8.0)
            diff = (base - val) * 0.08
            val = round(max(65.0, min(210.0, val - diff + random.gauss(0, 2.0))), 1)
            
            # Estimate trend looking forward
            trend, status = calculate_trend_and_status(val, val - 1.0)
            readings.append(CGMReading(
                value=val,
                unit="mg/dL",
                timestamp=pt_time,
                trend=trend,
                status=status,
                source=f"mock_{self.provider_name.lower()}"
            ))

        readings.reverse()
        return readings


class MockDexcom(BaseMockCGMProvider):
    provider_name = "Dexcom G7"

class MockLibre(BaseMockCGMProvider):
    provider_name = "FreeStyle Libre 3"

class MockXDrip(BaseMockCGMProvider):
    provider_name = "xDrip+ / Nightscout"

# Factory / Provider registry
_providers: Dict[str, CGMProvider] = {
    "dexcom": MockDexcom(),
    "freestyle libre": MockLibre(),
    "libre": MockLibre(),
    "xdrip": MockXDrip(),
    "mockdexcom": MockDexcom()
}

def get_cgm_provider(name: str = "dexcom") -> CGMProvider:
    clean_name = name.strip().lower()
    for key in _providers:
        if key in clean_name:
            return _providers[key]
    return _providers["dexcom"]
