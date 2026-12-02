from datetime import date, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from src.models.sources_model import SourcesModel


def create_source(
    session: Session,
    file_path: Path,
    domain_id: int,
    author: str | None,
    document_date: date | None,
) -> SourcesModel:
    source = SourcesModel(
        domain_id=domain_id,
        file_name=file_path.name,
        file_date=datetime.fromtimestamp(file_path.stat().st_mtime),
        author=author,
        document_date=document_date,
        content=file_path.read_text(encoding="utf-8-sig"),
    )
    session.add(source)
    session.flush()
    return source
