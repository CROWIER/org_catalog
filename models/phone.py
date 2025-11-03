from sqlalchemy.orm import relationship
from sqlalchemy import Column, Integer, String, ForeignKey

from config.database import Base


class Phone(Base):
    __tablename__ = "phones"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(String, nullable=False)
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=False)

    organization = relationship("Organization", back_populates="phones")

    def __repr__(self):
        return f"<Phone(id={self.id}, number='{self.number}')>""<Phone(id={self.id}, number='{self.number}')>"
