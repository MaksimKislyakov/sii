from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class AgentsModel(Base):
    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("domains.id"))
    name: Mapped[str] = mapped_column()
    description: Mapped[str | None] = mapped_column(Text, nullable=True)