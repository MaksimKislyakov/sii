from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import mapped_column, Mapped

from src.models.base_model import Base


class VariablesModel(Base):
    __tablename__ = "variables"
    __table_args__ = (UniqueConstraint("domain_id", "code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("domains.id"))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id"))
    code: Mapped[str] = mapped_column()
    name: Mapped[str] = mapped_column()
    value_type: Mapped[str] = mapped_column()
    author: Mapped[str | None] = mapped_column()
