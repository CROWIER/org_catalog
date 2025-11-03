from typing import List
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from models.activity import Activity
from schemas.activity import ActivityCreate
from repositories.activity_repository import ActivityRepository


class ActivityService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.activity_repo = ActivityRepository(db)

    MAX_NESTING_LEVEL = 3

    async def validate_unique_name(self, name: str) -> None:
        if await self.activity_repo.exists_by_name(name):
            raise HTTPException(
                status_code=400,
                detail=f"Деятельность с названием '{name}' уже существует"
            )

    async def validate_parent_exists(self, parent_id: int) -> Activity:
        parent = await self.activity_repo.get_by_id(parent_id)
        if not parent:
            raise HTTPException(
                status_code=404,
                detail=f"Родительская деятельность с ID {parent_id} не найдена"
            )
        return parent

    async def validate_nesting_level(self, parent_id: int) -> int:
        parent = await self.validate_parent_exists(parent_id)

        new_level = parent.level + 1
        if new_level > self.MAX_NESTING_LEVEL:
            raise HTTPException(
                status_code=400,
                detail=f"Превышен максимальный уровень вложенности ({self.MAX_NESTING_LEVEL}). "
                       f"Родительская деятельность '{parent.name}' находится на уровне {parent.level}"
            )

        return new_level

    async def create_activity(self, activity_data: ActivityCreate) -> Activity:
        await self.validate_unique_name(activity_data.name)

        level = 1
        if activity_data.parent_id:
            level = await self.validate_nesting_level(activity_data.parent_id)

        return await self.activity_repo.create(
            name=activity_data.name,
            parent_id=activity_data.parent_id,
            level=level
        )

    async def get_activity_by_id(self, activity_id: int) -> Activity:
        activity = await self.activity_repo.get_by_id(activity_id)
        if not activity:
            raise HTTPException(
                status_code=404,
                detail=f"Деятельность с ID {activity_id} не найдена"
            )
        return activity

    async def delete_activity(self, activity_id: int) -> bool:
        activity = await self.get_activity_by_id(activity_id)

        children = await self.activity_repo.get_children(activity_id)
        if children:
            child_names = [child.name for child in children]
            raise HTTPException(
                status_code=400,
                detail=f"Нельзя удалить деятельность: у неё есть дочерние элементы: {', '.join(child_names)}"
            )

        org_count = await self.activity_repo.count_organizations_by_activity(activity_id)
        if org_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Нельзя удалить деятельность которая привязана к организации"
            )

        return await self.activity_repo.delete(activity_id)

    async def get_all_activities(self) -> List[Activity]:
        return await self.activity_repo.get_all_with_children()

    async def get_activity_descendants(self, activity_id: int, include_self: bool = True) -> List[int]:
        await self.get_activity_by_id(activity_id)  # Проверка существования

        descendants = await self.activity_repo.get_descendants(activity_id)

        if not include_self and activity_id in descendants:
            descendants.remove(activity_id)

        return descendants
