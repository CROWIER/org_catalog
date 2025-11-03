import sys
import os
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.phone import Phone
from models.activity import Activity
from models.building import Building
from models.organization import Organization
from config.database import SessionLocal
from models.associations import organization_activity


async def clear_database(session: AsyncSession):
    await session.execute(text("DELETE FROM phones"))
    await session.execute(text("DELETE FROM organization_activity"))
    await session.execute(text("DELETE FROM organizations"))
    await session.execute(text("DELETE FROM activities"))
    await session.execute(text("DELETE FROM buildings"))

    await session.commit()


async def seed_buildings(session: AsyncSession):
    buildings_data = [
        {
            "address": "г. Москва, ул. Ленина, 1",
            "latitude": 55.7558,
            "longitude": 37.6176
        },
        {
            "address": "г. Москва, ул. Пушкина, 10",
            "latitude": 55.7600,
            "longitude": 37.6200
        },
        {
            "address": "г. Санкт-Петербург, Невский проспект, 28",
            "latitude": 59.9311,
            "longitude": 30.3609
        }
    ]

    buildings = []
    for data in buildings_data:
        building = Building(**data)
        session.add(building)
        buildings.append(building)

    await session.commit()

    for building in buildings:
        await session.refresh(building)

    return buildings


async def seed_activities(session: AsyncSession):
    food = Activity(name="Еда", level=1)
    trade = Activity(name="Торговля", level=1)
    services = Activity(name="Услуги", level=1)

    session.add_all([food, trade, services])
    await session.commit()
    await session.refresh(food)
    await session.refresh(trade)
    await session.refresh(services)

    meat = Activity(name="Мясная продукция", parent_id=food.id, level=2)
    dairy = Activity(name="Молочная продукция", parent_id=food.id, level=2)
    bakery = Activity(name="Хлебобулочные изделия", parent_id=food.id, level=2)

    clothing = Activity(name="Одежда", parent_id=trade.id, level=2)
    electronics = Activity(name="Электроника", parent_id=trade.id, level=2)

    hairdressing = Activity(name="Парикмахерские", parent_id=services.id, level=2)
    repair = Activity(name="Ремонт", parent_id=services.id, level=2)

    session.add_all([meat, dairy, bakery, clothing, electronics, hairdressing, repair])
    await session.commit()

    children_clothing = Activity(name="Детская одежда", parent_id=clothing.id, level=3)
    session.add(children_clothing)
    await session.commit()

    activities = [food, trade, services, meat, dairy, bakery, clothing, electronics, hairdressing, repair,
                  children_clothing]
    for activity in activities:
        await session.refresh(activity)

    return activities


async def seed_organizations(session: AsyncSession, buildings, activities):
    buildings_by_address = {b.address: b for b in buildings}
    activities_by_name = {a.name: a for a in activities}

    organizations_data = [
        {
            "name": 'Мясная лавка',
            "building_address": "г. Москва, ул. Ленина, 1",
            "activity_names": ["Мясная продукция"],
            "phone_numbers": ["8-495-123-45-67", "8-495-987-65-43"]
        },
        {
            "name": 'Молочный магазин',
            "building_address": "г. Москва, ул. Пушкина, 10",
            "activity_names": ["Молочная продукция"],
            "phone_numbers": ["8-495-555-12-34"]
        },
        {
            "name": 'Пекарня',
            "building_address": "г. Москва, ул. Ленина, 1",
            "activity_names": ["Хлебобулочные изделия"],
            "phone_numbers": ["8-495-777-88-99"]
        },
        {
            "name": 'Магазин игрушек',
            "building_address": "г. Санкт-Петербург, Невский проспект, 28",
            "activity_names": ["Детская одежда"],
            "phone_numbers": ["8-812-111-22-33", "8-812-444-55-66"]
        },
        {
            "name": 'Технодом',
            "building_address": "г. Москва, ул. Пушкина, 10",
            "activity_names": ["Электроника"],
            "phone_numbers": ["8-495-888-99-00"]
        },
        {
            "name": 'Барбершоп',
            "building_address": "г. Санкт-Петербург, Невский проспект, 28",
            "activity_names": ["Парикмахерские"],
            "phone_numbers": ["8-812-222-33-44"]
        },
        {
            "name": 'Продуктовый магазин',
            "building_address": "г. Москва, ул. Ленина, 1",
            "activity_names": ["Еда", "Мясная продукция", "Молочная продукция"],
            "phone_numbers": ["8-495-123-00-00"]
        }
    ]

    organizations = []

    for org_data in organizations_data:
        building = buildings_by_address[org_data["building_address"]]
        organization = Organization(
            name=org_data["name"],
            building_id=building.id
        )
        session.add(organization)
        await session.flush()
        await session.refresh(organization)

        def add_activities(sync_session):
            sync_org = sync_session.get(Organization, organization.id)
            for activity_name in org_data["activity_names"]:
                activity = activities_by_name[activity_name]
                sync_activity = sync_session.get(Activity, activity.id)
                sync_org.activities.append(sync_activity)

        await session.run_sync(add_activities)

        for phone_number in org_data["phone_numbers"]:
            phone = Phone(
                number=phone_number,
                organization_id=organization.id
            )
            session.add(phone)

        organizations.append(organization)

    await session.commit()

    return organizations


async def main():
    async with SessionLocal() as session:
        try:
            await clear_database(session)

            buildings = await seed_buildings(session)
            activities = await seed_activities(session)
            organizations = await seed_organizations(session, buildings, activities)

            print("Database seeded successfully!")

        except Exception as e:
            await session.rollback()
            print(f"Error seeding database: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(main())
