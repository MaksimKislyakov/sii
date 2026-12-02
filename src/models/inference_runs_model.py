from datetime import datetime

from sqlalchemy import JSON, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class InferenceRunsModel(Base):
    __tablename__ = "inference_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("domains.id"))
    user_name: Mapped[str] = mapped_column()
    mode: Mapped[str] = mapped_column()
    question: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column()
    result: Mapped[dict] = mapped_column(JSON)
