from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, DateTime

from app.shared.time_utils import utcnow

Base = declarative_base()


class BaseModel(Base):
    """Base model with common fields for all models."""

    __abstract__ = True

    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
