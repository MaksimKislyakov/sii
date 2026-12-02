from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import mapped_column, Mapped
from datetime import datetime, date

from src.models.base_model import Base

class SourcesModel(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    domain_id: Mapped[int] = mapped_column(ForeignKey("domains.id"))
    file_name: Mapped[str] = mapped_column()
    file_date: Mapped[datetime] = mapped_column()
    author: Mapped[str | None] = mapped_column()
    document_date: Mapped[date | None] = mapped_column()
    content: Mapped[str | None] = mapped_column(Text)
