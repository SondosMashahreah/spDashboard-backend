from sqlalchemy import select

from app.models.accounts import Device, SolarSystem


def systems(user):
    return select(SolarSystem).where(SolarSystem.owner_id == user.id)


def devices(user):
    return select(Device).join(SolarSystem).where(SolarSystem.owner_id == user.id)


def records(model, user):
    return select(model).where(model.device_id.in_(devices(user).with_only_columns(Device.id)))
