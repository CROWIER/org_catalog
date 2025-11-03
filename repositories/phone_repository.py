from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from models.phone import Phone
from .base_repository import BaseRepository


class PhoneRepository(BaseRepository[Phone]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Phone)

    async def get_by_number(self, number: str) -> Optional[Phone]:
        result = await self.db.execute(
            select(Phone).filter(Phone.number == number)
        )
        return result.scalar_one_or_none()

    async def search_by_number(self, number: str) -> List[Phone]:
        result = await self.db.execute(
            select(Phone).filter(Phone.number.ilike(f"%{number}%"))
        )
        return list(result.scalars().all())

    async def exists_by_number(self, number: str, exclude_id: Optional[int] = None) -> bool:
        query = select(Phone.id).filter(Phone.number == number)

        if exclude_id:
            query = query.filter(Phone.id != exclude_id)

        result = await self.db.execute(query)
        return result.scalar_one_or_none() is not None

    async def create_for_organization(self, number: str, organization_id: int) -> Phone:
        return await self.create(number=number, organization_id=organization_id)

    async def bulk_create(self, phones_data: List[dict]) -> List[Phone]:
        phones = [Phone(**data) for data in phones_data]
        self.db.add_all(phones)
        await self.db.commit()

        for phone in phones:
            await self.db.refresh(phone)

        return phones
