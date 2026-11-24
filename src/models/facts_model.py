from sqlalchemy import ForeignKey, JSON
from sqlalchemy.orm import mapped_column, Mapped

from src.models.base_model import Base
from datetime import datetime


class FactsModel(Base):
    __tablename__ = 'facts'

    id: Mapped[int] = mapped_column(primary_key=True)
    agent_id: Mapped[int] = mapped_column(ForeignKey("agents.id"))
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    variable_id: Mapped[int] = mapped_column(ForeignKey("variables.id"))
    value: Mapped[bool | int | str | float] = mapped_column(JSON)
    context_key: Mapped[str] = mapped_column()
    observed_at: Mapped[datetime] = mapped_column()
    author: Mapped[str] = mapped_column()