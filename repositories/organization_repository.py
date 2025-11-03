from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from typing import List, Optional

from models.organization import Organization
from models.building import Building
from models.phone import Phone
from models.activity import Activity
from models.associations import organization_activity
from .base_repository import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Organization)

    async def get_by_id_with_relations(self, organization_id: int) -> Optional[Organization]:
        result = await self.db.execute(
            select(Organization)
            .options(
                joinedload(Organization.building),
                selectinload(Organization.phones),
                selectinload(Organization.activities)
            )
            .filter(Organization.id == organization_id)
        )
        return result.scalar_one_or_none()

    async def get_all_with_relations(self, skip: int = 0, limit: int = 100) -> List[Organization]:
        result = await self.db.execute(
            select(Organization)
            .options(
                joinedload(Organization.building),
                selectinload(Organization.phones),
                selectinload(Organization.activities)
            )
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().unique().all())

    async def get_by_name(self, name: str) -> Optional[Organization]:
        result = await self.db.execute(
            select(Organization).filter(Organization.name == name)
        )
        return result.scalar_one_or_none()

    async def search_by_name(self, name: str) -> List[Organization]:
        result = await self.db.execute(
            select(Organization)
            .options(joinedload(Organization.building))
            .filter(Organization.name.ilike(f"%{name}%"))
        )
        return list(result.scalars().unique().all())

    async def get_by_building_id(self, building_id: int) -> List[Organization]:
        result = await self.db.execute(
            select(Organization)
            .options(joinedload(Organization.building))
            .filter(Organization.building_id == building_id)
        )
        return list(result.scalars().unique().all())

    async def get_by_activity_id(self, activity_id: int) -> List[Organization]:
        result = await self.db.execute(
            select(Organization)
            .options(joinedload(Organization.building))
            .join(organization_activity)
            .filter(organization_activity.c.activity_id == activity_id)
        )
        return list(result.scalars().unique().all())

    async def get_by_activity_ids(self, activity_ids: List[int]) -> List[Organization]:
        result = await self.db.execute(
            select(Organization)
            .options(joinedload(Organization.building))
            .join(organization_activity)
            .filter(organization_activity.c.activity_id.in_(activity_ids))
            .distinct()
        )
        return list(result.scalars().unique().all())

    async def get_by_location_rectangle(
            self,
            min_lat: float,
            max_lat: float,
            min_lon: float,
            max_lon: float
    ) -> List[Organization]:
        result = await self.db.execute(
            select(Organization)
            .options(joinedload(Organization.building))
            .join(Building)
            .filter(
                and_(
                    Building.latitude >= min_lat,
                    Building.latitude <= max_lat,
                    Building.longitude >= min_lon,
                    Building.longitude <= max_lon
                )
            )
        )
        return list(result.scalars().unique().all())

    async def get_all_with_buildings(self) -> List[Organization]:
        result = await self.db.execute(
            select(Organization).options(joinedload(Organization.building))
        )
        return list(result.scalars().unique().all())

    async def search_by_address(self, address: str) -> List[Organization]:
        """Найти организации по адресу здания"""
        result = await self.db.execute(
            select(Organization)
            .options(joinedload(Organization.building))
            .join(Building)
            .filter(Building.address.ilike(f"%{address}%"))
        )
        return list(result.scalars().unique().all())

    async def exists_by_name(self, name: str, exclude_id: Optional[int] = None) -> bool:
        query = select(Organization.id).filter(Organization.name == name)
        if exclude_id:
            query = query.filter(Organization.id != exclude_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none() is not None
