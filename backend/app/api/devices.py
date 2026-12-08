import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import User, Device
from app.schemas import DeviceOut, DeviceConnectRequest
from app.services.auth_service import get_current_user
from app.services.cgm_service import get_cgm_provider

router = APIRouter(prefix="/api/devices", tags=["CGM Devices"])

@router.get("", response_model=List[DeviceOut])
def get_user_devices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    devices = db.query(Device).filter(Device.user_id == current_user.id).all()
    if not devices:
        # Default mock providers
        dexcom = Device(
            user_id=current_user.id,
            provider="Dexcom",
            device_name="Dexcom G7",
            is_connected=True,
            battery_level=95
        )
        libre = Device(
            user_id=current_user.id,
            provider="FreeStyle Libre",
            device_name="FreeStyle Libre 3",
            is_connected=False,
            battery_level=0
        )
        xdrip = Device(
            user_id=current_user.id,
            provider="Other (via xDrip)",
            device_name="xDrip+ / Nightscout",
            is_connected=False,
            battery_level=0
        )
        db.add_all([dexcom, libre, xdrip])
        db.commit()
        devices = [dexcom, libre, xdrip]
    return devices

@router.post("/connect", response_model=DeviceOut)
def connect_device(
    req: DeviceConnectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Provider abstraction simulation
    cgm_provider = get_cgm_provider(req.provider)
    cgm_provider.connect(current_user.id)

    # Disconnect any previously connected device if connecting a new one
    devices = db.query(Device).filter(Device.user_id == current_user.id).all()
    target_device = None
    for d in devices:
        if d.provider.lower() in req.provider.lower() or req.provider.lower() in d.provider.lower():
            target_device = d
            d.is_connected = True
            d.last_sync_at = datetime.datetime.now(datetime.timezone.utc)
            d.battery_level = 96
        else:
            d.is_connected = False

    if not target_device:
        target_device = Device(
            user_id=current_user.id,
            provider=req.provider,
            device_name=req.device_name or f"{req.provider} Sensor",
            serial_number=req.serial_number or "GLUCO-SN-998",
            is_connected=True,
            battery_level=96,
            last_sync_at=datetime.datetime.now(datetime.timezone.utc)
        )
        db.add(target_device)

    db.commit()
    db.refresh(target_device)
    return target_device

@router.post("/disconnect/{device_id}", response_model=DeviceOut)
def disconnect_device(
    device_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    device = db.query(Device).filter(
        Device.id == device_id,
        Device.user_id == current_user.id
    ).first()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
        
    device.is_connected = False
    db.commit()
    db.refresh(device)
    return device
