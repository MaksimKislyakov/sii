import copy
import importlib
import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import Mock, patch

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from src.core.db import create_db_engine
from src.import_instruction import import_instruction
from src.models.base_model import Base
from src.models.domains_model import DomainsModel
from src.models.agents_model import AgentsModel
from src.models.sources_model import SourcesModel
from src.models.variables_model import VariablesModel
from src.models.facts_model import FactsModel
from src.models.rules_model import RulesModel
from src.models.rule_conditions_model import RuleConditionsModel
from src.models.rule_conclusions_model import RuleConclusionsModel


class ImportInstructionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.engine = create_db_engine("sqlite:///:memory:")
        self.addCleanup(self.engine.dispose)
        self.factory = sessionmaker(bind=self.engine)
        Base.metadata.create_all(self.engine)
        examples = Path(__file__).resolve().parents[1] / "examples"
        self.knowledge = json.loads((examples / "garden_answer.json").read_text())
        self.path = Path(self.temp.name) / "любая инструкция.txt"
        self.path.write_text((examples / "garden.txt").read_text(), encoding="utf-8")

    def load(self, knowledge=None, **kwargs):
        return import_instruction(self.path, json_answer=self.knowledge if knowledge is None else knowledge, session_factory=self.factory, **kwargs)

    def count(self, model):
        with self.factory() as session:
            return session.scalar(select(func.count()).select_from(model))

    def assert_database_empty(self):
        for model in (DomainsModel, AgentsModel, SourcesModel, VariablesModel, FactsModel, RulesModel, RuleConditionsModel, RuleConclusionsModel):
            self.assertEqual(self.count(model), 0, model.__tablename__)

    @patch("requests.post", side_effect=AssertionError("Unexpected HTTP request"))
    def test_saves_all_eight_tables_with_real_file_metadata(self, post):
        result = self.load()
        for model, count in ((DomainsModel, 1), (AgentsModel, 1), (SourcesModel, 1), (VariablesModel, 2), (FactsModel, 2), (RulesModel, 1), (RuleConditionsModel, 1), (RuleConclusionsModel, 1)):
            self.assertEqual(self.count(model), count)
        with self.factory() as session:
            source = session.get(SourcesModel, result["source_id"])
            self.assertEqual(source.file_name, self.path.name)
            self.assertEqual(source.file_date, datetime.fromtimestamp(self.path.stat().st_mtime))
            self.assertEqual(source.document_date, date(2026, 5, 14))
            self.assertEqual(source.author, "Мария Орлова")
            facts = list(session.scalars(select(FactsModel).order_by(FactsModel.id)))
            self.assertEqual([fact.value for fact in facts], [False, True])
            self.assertTrue(all(fact.author == "Олег Соколов" for fact in facts))
            self.assertTrue(all(fact.context_key == "Растение А" for fact in facts))
            self.assertEqual(facts[0].observed_at, datetime(2026, 5, 15, 9))
        post.assert_not_called()

    def test_new_topic_does_not_reuse_hardcoded_area_or_author(self):
        self.path.write_text("Температура воды 21.5 градуса. Режим автоматический.")
        knowledge = {
            "metadata": {"domain_name": "Контроль воды", "author": "Другой автор"},
            "variables": [{"id": "temperature", "name": "Температура воды", "type": "number"}, {"id": "mode", "name": "Режим", "type": "string"}],
            "facts": [{"variable": "temperature", "value": 21.5}, {"variable": "mode", "value": "автоматический"}], "rules": [],
        }
        result = self.load(knowledge)
        with self.factory() as session:
            self.assertEqual(session.get(DomainsModel, result["domain_id"]).name, "Контроль воды")
            self.assertEqual(session.get(SourcesModel, result["source_id"]).author, "Другой автор")
            self.assertIsNone(session.get(SourcesModel, result["source_id"]).document_date)
            facts = list(session.scalars(select(FactsModel).order_by(FactsModel.id)))
            self.assertEqual([fact.value for fact in facts], [21.5, "автоматический"])
            self.assertTrue(all(fact.observed_at is None and fact.context_key is None for fact in facts))

    def test_missing_metadata_remains_unknown_and_name_comes_from_file(self):
        knowledge = {"variables": [{"id": "signal", "name": "Сигнал присутствует", "type": "boolean"}], "facts": [{"variable": "signal", "value": True}], "rules": []}
        result = self.load(knowledge)
        with self.factory() as session:
            source = session.get(SourcesModel, result["source_id"])
            self.assertIsNone(source.author)
            self.assertIsNone(source.document_date)
            self.assertEqual(session.get(DomainsModel, result["domain_id"]).name, self.path.stem)
            self.assertEqual(session.get(AgentsModel, result["agent_id"]).name, self.path.stem)
            self.assertIsNone(session.scalar(select(FactsModel)).author)

    def test_changed_model_code_reuses_variable_and_rewrites_all_links(self):
        first = self.load()
        changed = json.loads(json.dumps(self.knowledge).replace('"soil_moist"', '"soil_wet"'))
        second = self.load(changed)
        self.assertEqual(first["variable_ids"]["soil_moist"], second["variable_ids"]["soil_wet"])
        self.assertEqual(self.count(VariablesModel), 2)
        self.assertEqual(self.count(DomainsModel), 1)
        self.assertEqual(self.count(AgentsModel), 1)
        self.assertEqual(self.count(SourcesModel), 2)
        with self.factory() as session:
            conditions = list(session.scalars(select(RuleConditionsModel)))
            self.assertTrue(all(row.variable_id == first["variable_ids"]["soil_moist"] for row in conditions))

    def test_selected_agent_supplies_existing_domain(self):
        first = self.load()
        second = self.load(agent_id=first["agent_id"])
        self.assertEqual(first["domain_id"], second["domain_id"])
        self.assertEqual(first["agent_id"], second["agent_id"])
        self.assertEqual(self.count(AgentsModel), 1)

    def test_agent_cannot_be_used_in_another_area(self):
        first = self.load()
        with self.assertRaisesRegex(ValueError, "другой предметной области"):
            self.load(agent_id=first["agent_id"], domain_name="Другая область")
        self.assertEqual(self.count(DomainsModel), 1)
        self.assertEqual(self.count(SourcesModel), 1)

    def test_every_record_is_rolled_back_on_undeclared_variable(self):
        knowledge = copy.deepcopy(self.knowledge)
        knowledge["rules"][0]["conclusions"][0]["variable"] = "missing"
        with self.assertRaisesRegex(ValueError, "Не объявлена переменная"):
            self.load(knowledge)
        self.assert_database_empty()

    def test_wrong_value_type_rolls_back_import(self):
        knowledge = copy.deepcopy(self.knowledge)
        knowledge["facts"][0]["value"] = "false"
        with self.assertRaisesRegex(ValueError, "не соответствует типу"):
            self.load(knowledge)
        self.assert_database_empty()

    def test_invented_quote_rolls_back_import(self):
        knowledge = copy.deepcopy(self.knowledge)
        knowledge["rules"][0]["quote"] = "An invented quote"
        with self.assertRaisesRegex(ValueError, "Цитата правила"):
            self.load(knowledge)
        self.assert_database_empty()

    def test_existing_code_with_different_meaning_is_not_silently_merged(self):
        self.load()
        changed = copy.deepcopy(self.knowledge)
        changed["variables"][0]["name"] = "Совсем другое свойство"
        with self.assertRaisesRegex(ValueError, "Код soil_moist уже занят"):
            self.load(changed)
        self.assertEqual(self.count(SourcesModel), 1)
        self.assertEqual(self.count(VariablesModel), 2)

    def test_model_receives_whole_document_once(self):
        extractor = Mock(return_value=self.knowledge)
        result = import_instruction(self.path, session_factory=self.factory, extractor=extractor)
        extractor.assert_called_once_with(self.path.read_text())
        self.assertEqual(result["rules_saved"], 1)

    def test_empty_file_does_not_call_extractor_or_write(self):
        self.path.write_text(" \n")
        extractor = Mock()
        with self.assertRaisesRegex(ValueError, "Файл инструкции пуст"):
            import_instruction(self.path, session_factory=self.factory, extractor=extractor)
        extractor.assert_not_called()
        self.assert_database_empty()

    def test_foreign_keys_are_enabled(self):
        with self.engine.connect() as connection:
            self.assertEqual(connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one(), 1)
        with self.assertRaises(IntegrityError):
            with self.factory.begin() as session:
                session.add(AgentsModel(domain_id=999, name="Orphan"))

    def test_unprocessed_fragments_are_returned_for_manual_review(self):
        knowledge = copy.deepcopy(self.knowledge)
        fragments = [{"quote": "Необычное условие", "reason": "Не поддерживается схемой"}]
        knowledge["unprocessed_fragments"] = fragments
        self.assertEqual(self.load(knowledge)["unprocessed_fragments"], fragments)

    def test_importing_modules_does_not_open_file_connect_or_call_model(self):
        modules = ["src.processing_instruction", "src.repository.domain_repository", "src.repository.source_repository", "src.repository.variables_repository", "src.repository.knowledge_repository", "src.import_instruction"]
        with (patch.object(Path, "read_text", side_effect=AssertionError("File read")), patch("requests.post", side_effect=AssertionError("HTTP")), patch("sqlalchemy.engine.Engine.connect", side_effect=AssertionError("Database"))):
            for name in modules:
                importlib.reload(importlib.import_module(name))
