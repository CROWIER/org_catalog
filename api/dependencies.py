from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from config.database import get_db
from services.building_service import BuildingService
from services.activity_service import ActivityService
from services.phone_service import PhoneService
from services.organization_service import OrganizationService


async def get_building_service(db: AsyncSession = Depends(get_db)) -> BuildingService:
    return BuildingService(db)


async def get_activity_service(db: AsyncSession = Depends(get_db)) -> ActivityService:
    return ActivityService(db)


async def get_phone_service(db: AsyncSession = Depends(get_db)) -> PhoneService:
    return PhoneService(db)


async def get_organization_service(db: AsyncSession = Depends(get_db)) -> OrganizationService:
    return OrganizationService(db)
