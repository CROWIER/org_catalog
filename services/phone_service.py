import re

from typing import List, Optional
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from models.phone import Phone
from schemas.phone import PhoneCreate
from repositories.phone_repository import PhoneRepository


class PhoneService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.phone_repo = PhoneRepository(db)

    def normalize_phone_number(self, number: str) -> str:
        if not number:
            raise HTTPException(status_code=400, detail="Номер телефона не может быть пустым")

        number = number.strip()

        normalized = re.sub(r'[^\d\+\-\(\)\s]', '', number)

        normalized = re.sub(r'\s+', ' ', normalized)

        if not normalized:
            raise HTTPException(
                status_code=400,
                detail="Номер телефона содержит только недопустимые символы"
            )

        return normalized.strip()

    def validate_phone_format(self, number: str) -> str:
        normalized = self.normalize_phone_number(number)

        if not re.search(r'\d', normalized):
            raise HTTPException(
                status_code=400,
                detail="Номер телефона должен содержать хотя бы одну цифру"
            )

        digits_only = re.sub(r'[^\d]', '', normalized)
        if len(digits_only) < 5:
            raise HTTPException(
                status_code=400,
                detail="Номер телефона слишком короткий (минимум 5 цифр)"
            )

        if len(digits_only) > 15:
            raise HTTPException(
                status_code=400,
                detail="Номер телефона слишком длинный (максимум 15 цифр)"
            )

        return normalized

    async def validate_unique_number(self, number: str, exclude_id: Optional[int] = None) -> None:
        if await self.phone_repo.exists_by_number(number, exclude_id):
            raise HTTPException(
                status_code=400,
                detail=f"Номер телефона '{number}' уже используется другой организацией"
            )

    async def validate_organization_exists(self, organization_id: int) -> None:
        from repositories.organization_repository import OrganizationRepository

        org_repo = OrganizationRepository(self.db)
        if not await org_repo.exists(organization_id):
            raise HTTPException(
                status_code=404,
                detail=f"Организация с ID {organization_id} не найдена"
            )

    async def create_phone(self, phone_data: PhoneCreate) -> Phone:
        normalized_number = self.validate_phone_format(phone_data.number)

        await self.validate_unique_number(normalized_number)

        await self.validate_organization_exists(phone_data.organization_id)

        return await self.phone_repo.create_for_organization(
            normalized_number,
            phone_data.organization_id
        )

    async def get_phone_by_id(self, phone_id: int) -> Phone:
        phone = await self.phone_repo.get_by_id(phone_id)
        if not phone:
            raise HTTPException(
                status_code=404,
                detail=f"Телефон с ID {phone_id} не найден"
            )
        return phone

    async def delete_phone(self, phone_id: int) -> bool:
        await self.get_phone_by_id(phone_id)
        return await self.phone_repo.delete(phone_id)

    async def create_multiple_phones(
            self,
            phone_numbers: List[str],
            organization_id: int
    ) -> List[Phone]:
        if not phone_numbers:
            return []

        await self.validate_organization_exists(organization_id)

        phones = []
        normalized_numbers = []

        for number in phone_numbers:
            if not number.strip():
                continue

            try:
                normalized = self.validate_phone_format(number)

                if normalized in normalized_numbers:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Дублирующийся номер в списке: '{normalized}'"
                    )

                await self.validate_unique_number(normalized)

                normalized_numbers.append(normalized)
            except HTTPException as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Ошибка в номере '{number}': {e.detail}"
                )

        phones_data = [
            {'number': number, 'organization_id': organization_id}
            for number in normalized_numbers
        ]

        if phones_data:
            phones = await self.phone_repo.bulk_create(phones_data)

        return phones

    async def search_phones_by_number(self, number: str) -> List[Phone]:
        if not number.strip():
            raise HTTPException(status_code=400)

        return await self.phone_repo.search_by_number(number.strip())

    def validate_phone_numbers_list(self, phone_numbers: List[str]) -> List[str]:
        if not phone_numbers:
            return []

        normalized_numbers = []
        seen_numbers = set()

        for number in phone_numbers:
            if not number.strip():
                continue

            try:
                normalized = self.validate_phone_format(number)

                if normalized in seen_numbers:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Дублирующийся номер в списке: '{normalized}'"
                    )

                seen_numbers.add(normalized)
                normalized_numbers.append(normalized)

            except HTTPException as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Ошибка в номере '{number}': {e.detail}"
                )

        return normalized_numbers
