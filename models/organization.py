from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, String, ForeignKey

from config.database import Base
from .associations import organization_activity


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    building_id = Column(Integer, ForeignKey('buildings.id'), nullable=False)

    building = relationship("Building", back_populates="organizations")

    phones = relationship("Phone", back_populates="organization", cascade="all, delete-orphan")

    activities = relationship("Activity", secondary=organization_activity, back_populates="organizations")
