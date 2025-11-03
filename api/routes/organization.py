from fastapi import APIRouter, Depends, Query, Path
from typing import List

from services.organization_service import OrganizationService
from schemas.organization import (
    OrganizationResponse,
    OrganizationListResponse
)

from api.dependencies import get_organization_service

router = APIRouter()


@router.get("/", response_model=List[OrganizationResponse])
async def get_organizations(
    organization_service: OrganizationService = Depends(get_organization_service)
):
    return await organization_service.get_all_organizations()


@router.get("/{organization_id}", response_model=OrganizationResponse)
async def get_organization(
    organization_id: int = Path(..., gt=0, description="Id организации"),
    organization_service: OrganizationService = Depends(get_organization_service)
):
    return await organization_service.get_organization_by_id(organization_id)


@router.get("/by-building/{building_id}", response_model=List[OrganizationListResponse])
async def get_organizations_by_building(
    building_id: int = Path(..., gt=0, description="Id здания"),
    organization_service: OrganizationService = Depends(get_organization_service)
):
    return await organization_service.get_organizations_by_building(building_id)


@router.get("/by-activity/{activity_id}", response_model=List[OrganizationListResponse])
async def get_organizations_by_activity(
    activity_id: int = Path(..., gt=0, description="Id вида деятельности"),
    include_descendants: bool = Query(True, description="Добавить организации дочерних видов деятельности?"),
    organization_service: OrganizationService = Depends(get_organization_service)
):
    return await organization_service.get_organizations_by_activity(activity_id, include_descendants)


@router.get("/search/by-name", response_model=List[OrganizationListResponse])
async def search_organizations_by_name(
    name: str = Query(..., min_length=1, description="Название организации для поиска"),
    organization_service: OrganizationService = Depends(get_organization_service)
):
    return await organization_service.search_organizations_by_name(name)


@router.get("/search/by-location/rectangle", response_model=List[OrganizationListResponse])
async def get_organizations_by_rectangle(
    min_latitude: float = Query(..., ge=-90, le=90, description="Минимальная широта"),
    max_latitude: float = Query(..., ge=-90, le=90, description="Максимальная широта"),
    min_longitude: float = Query(..., ge=-180, le=180, description="Минимальная долгота"),
    max_longitude: float = Query(..., ge=-180, le=180, description="Максимальная долгота"),
    organization_service: OrganizationService = Depends(get_organization_service)
):
    return await organization_service.get_organizations_by_rectangle(
        min_latitude, max_latitude, min_longitude, max_longitude
    )


@router.get("/search/by-location/radius", response_model=List[OrganizationListResponse])
async def get_organizations_by_radius(
    latitude: float = Query(..., ge=-90, le=90, description="Широта центральной точки"),
    longitude: float = Query(..., ge=-180, le=180, description="Долгота центральной точки"),
    radius_km: float = Query(..., gt=0, le=100, description="Радиус поиска в километрах"),
    organization_service: OrganizationService = Depends(get_organization_service)
):
    return await organization_service.get_organizations_by_radius(latitude, longitude, radius_km)
