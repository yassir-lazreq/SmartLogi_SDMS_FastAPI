"""SQLAlchemy database model for zones."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Zone(Base):
    """A geographic zone identified by a unique name and postal code."""

    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)