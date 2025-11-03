from typing import List, Optional
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from repositories.building_repository import BuildingRepository
from schemas.building import BuildingCreate
from models.building import Building


class BuildingService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.building_repo = BuildingRepository(db)

    def validate_coordinates(self, latitude: float, longitude: float) -> None:
        if not (-90 <= latitude <= 90):
            raise HTTPException(
                status_code=400,
                detail=f"Широта должна быть между -90 и 90"
            )

        if not (-180 <= longitude <= 180):
            raise HTTPException(
                status_code=400,
                detail=f"Долгота должна быть между -180 и 180"
            )

    async def validate_unique_address(self, address: str, exclude_id: Optional[int] = None) -> None:
        if await self.building_repo.exists_by_address(address, exclude_id):
            raise HTTPException(
                status_code=400,
                detail=f"Здание с адресом '{address}' уже существует"
            )

    async def create_building(self, building_data: BuildingCreate) -> Building:
        self.validate_coordinates(building_data.latitude, building_data.longitude)

        await self.validate_unique_address(building_data.address)

        return await self.building_repo.create(
            address=building_data.address,
            latitude=building_data.latitude,
            longitude=building_data.longitude
        )

    async def get_building_by_id(self, building_id: int) -> Building:
        building = await self.building_repo.get_by_id(building_id)
        if not building:
            raise HTTPException(
                status_code=404,
                detail=f"Здание с ID {building_id} не найдено"
            )
        return building

    async def delete_building(self, building_id: int) -> bool:
        building = await self.get_building_by_id(building_id)

        organization_count = await self.building_repo.count_organizations(building_id)
        if organization_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Нельзя удалить здание: в нём находится {organization_count} организаций"
            )

        return await self.building_repo.delete(building_id)

    async def get_all_buildings(self) -> List[Building]:
        return await self.building_repo.get_all()

    async def search_buildings_by_address(self, address: str) -> List[Building]:
        if not address.strip():
            raise HTTPException(status_code=400)

        return await self.building_repo.search_by_address(address.strip())

    async def get_buildings_in_rectangle(
            self,
            min_latitude: float,
            max_latitude: float,
            min_longitude: float,
            max_longitude: float
    ) -> List[Building]:
        self.validate_coordinates(min_latitude, min_longitude)
        self.validate_coordinates(max_latitude, max_longitude)

        if min_latitude >= max_latitude:
            raise HTTPException(
                status_code=400,
                detail="Минимальная широта должна быть меньше максимальной"
            )

        if min_longitude >= max_longitude:
            raise HTTPException(
                status_code=400,
                detail="Минимальная долгота должна быть меньше максимальной"
            )

        return await self.building_repo.get_buildings_in_rectangle(
            min_latitude, max_latitude, min_longitude, max_longitude
        )
