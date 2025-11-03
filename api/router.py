from fastapi import APIRouter

api_router = APIRouter()


def include_routers():
    from api.routes import organization

    api_router.include_router(organization.router, prefix="/organizations", tags=["organizations"])


include_routers()