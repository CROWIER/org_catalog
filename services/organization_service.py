from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from fastapi import HTTPException
from geopy.distance import geodesic

from models.organization import Organization
from services.phone_service import PhoneService
from services.building_service import BuildingService
from services.activity_service import ActivityService
from repositories.phone_repository import PhoneRepository
from repositories.building_repository import BuildingRepository
from repositories.activity_repository import ActivityRepository
from schemas.organization import OrganizationCreate, OrganizationUpdate
from repositories.organization_repository import OrganizationRepository


class OrganizationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.organization_repo = OrganizationRepository(db)
        self.building_repo = BuildingRepository(db)
        self.activity_repo = ActivityRepository(db)
        self.phone_repo = PhoneRepository(db)

        self.building_service = BuildingService(db)
        self.activity_service = ActivityService(db)
        self.phone_service = PhoneService(db)

    async def validate_unique_name(self, name: str, exclude_id: Optional[int] = None) -> None:
        if await self.organization_repo.exists_by_name(name, exclude_id):
            raise HTTPException(
                status_code=400,
                detail=f"Организация с названием '{name}' уже существует"
            )

    async def validate_building_exists(self, building_id: int) -> None:
        if not await self.building_repo.exists(building_id):
            raise HTTPException(
                status_code=404,
                detail=f"Здание с ID {building_id} не найдено"
            )

    async def validate_activities_exist(self, activity_ids: List[int]) -> List[int]:
        if not activity_ids:
            return []

        unique_ids = list(set(activity_ids))

        for activity_id in unique_ids:
            if not await self.activity_repo.exists(activity_id):
                raise HTTPException(
                    status_code=404,
                    detail=f"Вид деятельности с ID {activity_id} не найден"
                )

        return unique_ids

    async def create_organization(self, organization_data: OrganizationCreate) -> Organization:
        await self.validate_unique_name(organization_data.name)

        await self.validate_building_exists(organization_data.building_id)

        valid_activity_ids = await self.validate_activities_exist(organization_data.activity_ids)

        validated_phone_numbers = []
        if organization_data.phone_numbers:
            validated_phone_numbers = self.phone_service.validate_phone_numbers_list(
                organization_data.phone_numbers
            )

            for number in validated_phone_numbers:
                await self.phone_service.validate_unique_number(number)

        organization = await self.organization_repo.create(
            name=organization_data.name,
            building_id=organization_data.building_id
        )

        try:
            if validated_phone_numbers:
                phones_data = [
                    {'number': number, 'organization_id': organization.id}
                    for number in validated_phone_numbers
                ]
                phones = await self.phone_repo.bulk_create(phones_data)
                organization.phones = phones

            if valid_activity_ids:
                activities = []
                for activity_id in valid_activity_ids:
                    activity = await self.activity_repo.get_by_id(activity_id)
                    if activity:
                        activities.append(activity)
                organization.activities = activities
                await self.db.commit()

            await self.db.refresh(organization)

            return organization

        except Exception as e:
            await self.db.rollback()
            await self.organization_repo.delete(organization.id)
            raise HTTPException(
                status_code=500,
                detail=f"Ошибка при создании организации: {str(e)}"
            )

    async def get_organization_by_id(self, organization_id: int) -> Organization:
        organization = await self.organization_repo.get_by_id_with_relations(organization_id)
        if not organization:
            raise HTTPException(
                status_code=404,
                detail=f"Организация с ID {organization_id} не найдена"
            )
        return organization

    async def update_organization(self, organization_id: int, organization_data: OrganizationUpdate) -> Organization:
        organization = await self.get_organization_by_id(organization_id)

        update_data = {}

        if organization_data.name is not None:
            await self.validate_unique_name(organization_data.name, exclude_id=organization_id)
            update_data['name'] = organization_data.name

        if organization_data.building_id is not None:
            await self.validate_building_exists(organization_data.building_id)
            update_data['building_id'] = organization_data.building_id

        if update_data:
            organization = await self.organization_repo.update(organization, **update_data)

        if organization_data.activity_ids is not None:
            valid_activity_ids = await self.validate_activities_exist(organization_data.activity_ids)

            organization.activities.clear()

            if valid_activity_ids:
                for activity_id in valid_activity_ids:
                    activity = await self.activity_repo.get_by_id(activity_id)
                    if activity:
                        organization.activities.append(activity)

            await self.db.commit()

        await self.db.refresh(organization)
        return organization

    async def delete_organization(self, organization_id: int) -> bool:
        organization = await self.get_organization_by_id(organization_id)

        try:
            return await self.organization_repo.delete(organization_id)

        except Exception as e:
            await self.db.rollback()
            raise HTTPException(
                status_code=500,
                detail=f"Ошибка при удалении организации: {str(e)}"
            )

    async def get_organizations_by_building(self, building_id: int) -> List[Organization]:
        await self.building_service.get_building_by_id(building_id)

        return await self.organization_repo.get_by_building_id(building_id)

    async def get_organizations_by_activity(
            self,
            activity_id: int,
            include_descendants: bool = True
    ) -> List[Organization]:
        await self.activity_service.get_activity_by_id(activity_id)

        if include_descendants:
            activity_ids = await self.activity_service.get_activity_descendants(activity_id, include_self=True)
        else:
            activity_ids = [activity_id]

        return await self.organization_repo.get_by_activity_ids(activity_ids)

    async def search_organizations_by_name(self, name: str) -> List[Organization]:
        if not name.strip():
            raise HTTPException(status_code=400, detail="Поисковый запрос не может быть пустым")

        return await self.organization_repo.search_by_name(name.strip())

    async def get_organizations_by_rectangle(
            self,
            min_latitude: float,
            max_latitude: float,
            min_longitude: float,
            max_longitude: float
    ) -> List[Organization]:
        self.building_service.validate_coordinates(min_latitude, min_longitude)
        self.building_service.validate_coordinates(max_latitude, max_longitude)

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

        return await self.organization_repo.get_by_location_rectangle(
            min_latitude, max_latitude, min_longitude, max_longitude
        )

    async def get_organizations_by_radius(
            self,
            latitude: float,
            longitude: float,
            radius_km: float
    ) -> List[Organization]:
        self.building_service.validate_coordinates(latitude, longitude)

        if radius_km <= 0:
            raise HTTPException(status_code=400, detail="Радиус должен быть положительным")

        if radius_km > 100:
            raise HTTPException(status_code=400, detail="Радиус не должен превышать 100 км")

        organizations = await self.organization_repo.get_all_with_buildings()

        filtered_organizations = []
        center_point = (latitude, longitude)

        for org in organizations:
            org_point = (org.building.latitude, org.building.longitude)
            distance = geodesic(center_point, org_point).kilometers

            if distance <= radius_km:
                filtered_organizations.append(org)

        return filtered_organizations

    async def search_organizations_by_address(self, address: str) -> List[Organization]:
        if not address.strip():
            raise HTTPException(status_code=400, detail="Адрес не может быть пустым")

        return await self.organization_repo.search_by_address(address.strip())

    async def get_all_organizations(self) -> List[Organization]:
        return await self.organization_repo.get_all_with_relations()
