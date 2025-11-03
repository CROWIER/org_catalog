from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from typing import List, Optional, Set

from models.activity import Activity
from .base_repository import BaseRepository


class ActivityRepository(BaseRepository[Activity]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Activity)

    async def get_by_name(self, name: str) -> Optional[Activity]:
        result = await self.db.execute(
            select(Activity).filter(Activity.name == name)
        )
        return result.scalar_one_or_none()

    async def search_by_name(self, name: str) -> List[Activity]:
        result = await self.db.execute(
            select(Activity).filter(Activity.name.ilike(f"%{name}%"))
        )
        return list(result.scalars().all())

    async def get_root_activities(self) -> List[Activity]:
        result = await self.db.execute(
            select(Activity).filter(Activity.parent_id.is_(None))
        )
        return list(result.scalars().all())

    async def get_children(self, parent_id: int) -> List[Activity]:
        result = await self.db.execute(
            select(Activity).filter(Activity.parent_id == parent_id)
        )
        return list(result.scalars().all())

    async def get_all_with_children(self) -> List[Activity]:
        result = await self.db.execute(
            select(Activity).options(joinedload(Activity.children))
        )
        return list(result.scalars().unique().all())

    async def get_descendants(self, activity_id: int) -> List[int]:
        async def _get_descendants_recursive(current_id: int, visited: Set[int]) -> List[int]:
            if current_id in visited:
                return []  # Защита от циклических ссылок

            visited.add(current_id)
            result = [current_id]

            children = await self.get_children(current_id)
            for child in children:
                descendants = await _get_descendants_recursive(child.id, visited)
                result.extend(descendants)

            return result

        return await _get_descendants_recursive(activity_id, set())

    async def count_organizations_by_activity(self, activity_id: int, include_descendants: bool = True) -> int:
        from models.organization import Organization
        from models.associations import organization_activity

        if include_descendants:
            activity_ids = await self.get_descendants(activity_id)
        else:
            activity_ids = [activity_id]

        result = await self.db.execute(
            select(func.count(func.distinct(Organization.id)))
            .join(organization_activity)
            .filter(organization_activity.c.activity_id.in_(activity_ids))
        )
        return result.scalar_one()

    async def exists_by_name(self, name: str) -> bool:
        activity_name = await self.get_by_name(name)
        return activity_name is not None
