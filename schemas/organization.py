from typing import List
from pydantic import BaseModel, validator

from .phone import PhoneSimpleResponse
from .building import BuildingResponse
from .activity import ActivityListResponse


class OrganizationBase(BaseModel):
    name: str
    building_id: int


class OrganizationCreate(OrganizationBase):
    phone_numbers: List[str] = []
    activity_ids: List[int] = []

    @validator('name')
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('Название организации не может быть пустым')
        return v.strip()

    @validator('building_id')
    def validate_building_id(cls, v):
        if v <= 0:
            raise ValueError('ID здания должен быть положительным числом')
        return v


class OrganizationUpdate(BaseModel):
    name: str | None = None
    building_id: int | None = None
    activity_ids: List[int] | None = None

    @validator('name')
    def validate_name(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Название организации не может быть пустым')
        return v.strip() if v else v

    @validator('building_id')
    def validate_building_id(cls, v):
        if v is not None and v <= 0:
            raise ValueError('ID здания должен быть положительным числом')
        return v


class OrganizationResponse(OrganizationBase):
    id: int
    phones: List[PhoneSimpleResponse] = []
    activities: List[ActivityListResponse] = []
    building: BuildingResponse

    class Config:
        from_attributes = True


class OrganizationListResponse(BaseModel):
    id: int
    name: str
    building: BuildingResponse

    class Config:
        from_attributes = True


class OrganizationSearchResponse(BaseModel):
    id: int
    name: str
    address: str
    phone_count: int
    activity_count: int

    class Config:
        from_attributes = True


class OrganizationSummaryResponse(BaseModel):
    id: int
    name: str
    building_address: str
    main_activities: List[str] = []
    phone_numbers: List[str] = []

    class Config:
        from_attributes = True
