from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.domains_model import DomainsModel


def get_or_create_domain(
    session: Session, name: str, description: str | None = None
) -> DomainsModel:
    name = name.strip()
    if not name:
        raise ValueError("Название предметной области пустое")
    domain = session.scalar(
        select(DomainsModel).where(DomainsModel.name == name).order_by(DomainsModel.id)
    )
    if domain is None:
        domain = DomainsModel(name=name, description=description)
        session.add(domain)
        session.flush()
    return domain
