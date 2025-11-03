from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from typing import List, Optional

from models.building import Building
from .base_repository import BaseRepository


class BuildingRepository(BaseRepository[Building]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Building)

    async def get_by_address(self, address: str) -> Optional[Building]:
        result = await self.db.execute(
            select(Building).filter(Building.address == address)
        )
        return result.scalar_one_or_none()

    async def search_by_address(self, address: str) -> List[Building]:
        result = await self.db.execute(
            select(Building).filter(Building.address.ilike(f"%{address}%"))
        )
        return list(result.scalars().all())

    async def get_buildings_in_rectangle(
            self,
            min_lat: float,
            max_lat: float,
            min_lon: float,
            max_lon: float
    ) -> List[Building]:
        result = await self.db.execute(
            select(Building).filter(
                and_(
                    Building.latitude >= min_lat,
                    Building.latitude <= max_lat,
                    Building.longitude >= min_lon,
                    Building.longitude <= max_lon
                )
            )
        )
        return list(result.scalars().all())

    async def exists_by_address(self, address: str, exclude_id: Optional[int] = None) -> bool:
        query = select(Building.id).filter(Building.address == address)
        if exclude_id:
            query = query.filter(Building.id != exclude_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none() is not None

    async def count_organizations(self, building_id: int) -> int:
        from models.organization import Organization

        result = await self.db.execute(
            select(func.count()).select_from(Organization).filter(
                Organization.building_id == building_id
            )
        )
        return result.scalar_one()
