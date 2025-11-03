from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, String, ForeignKey

from config.database import Base
from .associations import organization_activity


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    parent_id = Column(Integer, ForeignKey('activities.id'), nullable=True)
    level = Column(Integer, default=1)

    parent = relationship("Activity", remote_side=[id], back_populates="children")
    children = relationship("Activity", back_populates="parent")

    organizations = relationship("Organization", secondary=organization_activity, back_populates="activities")
