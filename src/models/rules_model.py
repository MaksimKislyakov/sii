from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class RulesModel(Base):
    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    agent_id: Mapped[int] = mapped_column(ForeignKey("agents.id"))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"))
    quote: Mapped[str] = mapped_column(Text)
    condition_operator: Mapped[str] = mapped_column()
    priority: Mapped[int] = mapped_column()
    author: Mapped[str | None] = mapped_column()

    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    superseded_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("rules.id", name="fk_rules_superseded_by_id_rules")
    )
