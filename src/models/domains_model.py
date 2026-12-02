from sqlalchemy import Text
from sqlalchemy.orm import mapped_column, Mapped

from src.models.base_model import Base

class DomainsModel(Base):
    __tablename__ = "domains"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()
    description: Mapped[str | None] = mapped_column(Text)