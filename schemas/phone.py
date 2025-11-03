import re

from pydantic import BaseModel, validator


class PhoneBase(BaseModel):
    number: str


class PhoneCreate(PhoneBase):
    organization_id: int

    @validator('number')
    def validate_phone_number(cls, v):
        if not v.strip():
            raise ValueError('Номер телефона не может быть пустым')

        phone_pattern = r'^[\d\s\-\(\)\+]+$'
        if not re.match(phone_pattern, v.strip()):
            raise ValueError('Неверный формат номера телефона')

        return v.strip()


class PhoneSimpleResponse(BaseModel):
    id: int
    number: str

    class Config:
        from_attributes = True
