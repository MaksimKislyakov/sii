from sqlalchemy import ForeignKey, JSON
from sqlalchemy.orm import mapped_column, Mapped

from src.models.base_model import Base


class RuleConditionsModel(Base):
    __tablename__ = "rule_conditions"

    id: Mapped[int] = mapped_column(primary_key=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey('rules.id'))
    variable_id: Mapped[int] = mapped_column(ForeignKey('variables.id'))
    value: Mapped[bool | int | str | float] = mapped_column(JSON)