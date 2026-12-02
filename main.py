"""Run the local sandbox: poetry run python -m main."""

import uvicorn
from alembic import command
from alembic.config import Config

from src.core.config import PROJECT_ROOT


def main():
    configuration = Config(str(PROJECT_ROOT / "alembic.ini"))
    command.upgrade(configuration, "head")
    uvicorn.run("src.api.app:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
