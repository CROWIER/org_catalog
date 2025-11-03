from typing import List, Optional
from pydantic import BaseModel, validator


class ActivityBase(BaseModel):
    name: str
    parent_id: Optional[int] = None


class ActivityCreate(ActivityBase):

    @validator('name')
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('Название деятельности не может быть пустым')
        return v.strip()


class ActivityResponse(ActivityBase):
    id: int
    level: int
    children: List['ActivityResponse'] = []

    class Config:
        from_attributes = True


class ActivityTreeResponse(BaseModel):
    id: int
    name: str
    level: int
    children: List['ActivityTreeResponse'] = []

    class Config:
        from_attributes = True


class ActivityListResponse(BaseModel):
    id: int
    name: str
    level: int
    parent_id: Optional[int] = None

    class Config:
        from_attributes = True


ActivityResponse.model_rebuild()
ActivityTreeResponse.model_rebuild()
