from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.accounts import Device, FaultEvent, Measurement, SolarSystem, User
from app.repositories import ownership
from app.services.sessions import owner

router = APIRouter(tags=["My systems"])
Owner = Annotated[User, Depends(owner)]
DB = Annotated[Session, Depends(get_db)]


def required(value):
    if value is None:
        raise HTTPException(404, "not_found")
    return value


@router.get("/solar-systems")
@router.get("/systems", include_in_schema=False)
def systems(user: Owner, db: DB):
    return db.scalars(ownership.systems(user).order_by(SolarSystem.name)).all()


@router.get("/systems/{system_id}")
def system(system_id: UUID, user: Owner, db: DB):
    return required(db.scalar(ownership.systems(user).where(SolarSystem.id == system_id)))


@router.get("/devices")
def devices(user: Owner, db: DB):
    return db.scalars(ownership.devices(user).order_by(Device.serial)).all()


@router.get("/devices/{device_id}")
def device(device_id: UUID, user: Owner, db: DB):
    return required(db.scalar(ownership.devices(user).where(Device.id == device_id)))


@router.get("/devices/{device_id}/latest")
def latest(device_id: UUID, user: Owner, db: DB):
    device(device_id, user, db)
    return db.scalar(ownership.records(Measurement, user).where(
        Measurement.device_id == device_id).order_by(Measurement.sampled_at.desc()).limit(1))


@router.get("/devices/{device_id}/measurements")
def measurements(device_id: UUID, user: Owner, db: DB):
    device(device_id, user, db)
    return db.scalars(ownership.records(Measurement, user).where(
        Measurement.device_id == device_id).order_by(Measurement.sampled_at.desc()).limit(100)).all()


@router.get("/measurements/{reading_id}")
def reading(reading_id: UUID, user: Owner, db: DB):
    return required(db.scalar(ownership.records(Measurement, user).where(Measurement.id == reading_id)))


@router.get("/devices/{device_id}/faults")
def faults(device_id: UUID, user: Owner, db: DB):
    device(device_id, user, db)
    return db.scalars(ownership.records(FaultEvent, user).where(
        FaultEvent.device_id == device_id).order_by(FaultEvent.started_at.desc()).limit(100)).all()


@router.get("/faults/{event_id}")
def fault(event_id: UUID, user: Owner, db: DB):
    return required(db.scalar(ownership.records(FaultEvent, user).where(FaultEvent.id == event_id)))
