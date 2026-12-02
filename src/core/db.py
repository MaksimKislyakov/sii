from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from src.core.config import get_database_url
from src.models import (
    agents_model,
    domains_model,
    facts_model,
    rule_conclusions_model,
    rule_conditions_model,
    rules_model,
    sources_model,
    variables_model,
)


def _enable_foreign_keys(connection, connection_record):
    previous = connection.autocommit
    connection.autocommit = True
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()
        connection.autocommit = previous


def create_db_engine(url: str | None = None):
    database_engine = create_engine(url or get_database_url())
    if database_engine.dialect.name == "sqlite":
        event.listen(database_engine, "connect", _enable_foreign_keys)
    return database_engine


engine = create_db_engine()
SessionFactory = sessionmaker(bind=engine)

# Register persisted inference history in the shared metadata.
from src.models import inference_runs_model
