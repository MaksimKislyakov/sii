import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect, select
from sqlalchemy.orm import sessionmaker

from src.core.db import create_db_engine
from src.models.base_model import Base
from src.models.domains_model import DomainsModel
from src.models.agents_model import AgentsModel
from src.models.sources_model import SourcesModel
from src.models.variables_model import VariablesModel
from src.models.facts_model import FactsModel
from src.models.rules_model import RulesModel
from src.models.rule_conditions_model import RuleConditionsModel
from src.models.rule_conclusions_model import RuleConclusionsModel


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(__file__).resolve().parents[1]
        self.url = f"sqlite:///{Path(self.temp.name) / 'migration.db'}"
        self.environment = patch.dict(os.environ, {"DATABASE_URL": self.url})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.config = Config(str(self.root / "alembic.ini"))
        self.engine = create_db_engine(self.url)
        self.addCleanup(self.engine.dispose)

    def snapshot(self):
        with self.engine.connect() as connection:
            return {
                table.name: connection.execute(select(table).order_by(table.c.id)).all()
                for table in Base.metadata.sorted_tables
            }

    def seed_existing_schema(self):
        factory = sessionmaker(bind=self.engine)
        with factory.begin() as session:
            domain = DomainsModel(name="Существующая область", description="Сохранить описание")
            session.add(domain)
            session.flush()
            agent = AgentsModel(domain_id=domain.id, name="Существующий агент")
            source = SourcesModel(domain_id=domain.id, file_name="old.txt", file_date=datetime(2025, 1, 2), author="Автор источника", document_date=date(2025, 1, 1))
            session.add_all([agent, source])
            session.flush()
            variable = VariablesModel(domain_id=domain.id, source_id=source.id, code="signal_present", name="Сигнал присутствует", value_type="boolean", author="Автор переменной")
            rule = RulesModel(agent_id=agent.id, source_id=source.id, quote="Сохранить цитату.", condition_operator="and", priority=2, author="Автор правила")
            session.add_all([variable, rule])
            session.flush()
            session.add_all([
                FactsModel(agent_id=agent.id, source_id=source.id, variable_id=variable.id, value=False, context_key="Объект А", observed_at=datetime(2025, 1, 2, 10), author="Автор факта"),
                RuleConditionsModel(rule_id=rule.id, variable_id=variable.id, value=False),
                RuleConclusionsModel(rule_id=rule.id, variable_id=variable.id, value=True),
            ])

    def test_fresh_migrations_match_models_and_cli_works_from_another_folder(self):
        command.upgrade(self.config, "head")
        with self.engine.connect() as connection:
            self.assertEqual(compare_metadata(MigrationContext.configure(connection), Base.metadata), [])
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(self.root)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, "-m", "src.import_instruction", str(self.root / "examples/garden.txt"), "--answer-json", str(self.root / "examples/garden_answer.json")],
            cwd=self.temp.name, env=environment, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["facts_saved"], 2)
        self.assertEqual(report["rules_saved"], 1)
        with self.engine.connect() as connection:
            self.assertEqual(connection.exec_driver_sql("PRAGMA foreign_key_check").all(), [])
            self.assertEqual(connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one(), 1)

    def test_existing_rows_and_relations_survive_upgrade_and_downgrade(self):
        command.upgrade(self.config, "42d304bf6b1c")
        self.seed_existing_schema()
        before = self.snapshot()
        self.engine.dispose()
        command.upgrade(self.config, "head")
        self.assertEqual(self.snapshot(), before)
        with self.engine.connect() as connection:
            self.assertEqual(connection.exec_driver_sql("PRAGMA foreign_key_check").all(), [])
        self.engine.dispose()
        command.downgrade(self.config, "42d304bf6b1c")
        self.assertEqual(self.snapshot(), before)
        self.engine.dispose()
        command.upgrade(self.config, "head")
        self.assertEqual(self.snapshot(), before)

    def test_downgrade_does_not_invent_values_for_missing_metadata(self):
        command.upgrade(self.config, "head")
        with self.engine.begin() as connection:
            connection.execute(DomainsModel.__table__.insert().values(name="Без описания", description=None))
        self.engine.dispose()
        with self.assertRaisesRegex(RuntimeError, "NULL values exist"):
            command.downgrade(self.config, "42d304bf6b1c")
        self.assertTrue(next(column for column in inspect(self.engine).get_columns("domains") if column["name"] == "description")["nullable"])
