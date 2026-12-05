"""Local API. The UI role switch is a demo persona, not authentication."""

import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from requests import RequestException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from src.api.schemas import (
    AgentInput,
    ChatInput,
    ExtractionInput,
    FactInput,
    ImportInput,
    InferenceInput,
    MergeRulesInput,
    NamedInput,
    RuleInput,
    ValidationInput,
    VariableInput,
)
from src.core.config import PROJECT_ROOT
from src.core.db import SessionFactory
from src.data.chat_prompt import CHAT_PROMPT
from src.import_instruction import import_instruction
from src.models.agents_model import AgentsModel
from src.models.domains_model import DomainsModel
from src.models.facts_model import FactsModel
from src.models.inference_runs_model import InferenceRunsModel
from src.models.rule_conclusions_model import RuleConclusionsModel
from src.models.rule_conditions_model import RuleConditionsModel
from src.models.rules_model import RulesModel
from src.models.sources_model import SourcesModel
from src.models.variables_model import VariablesModel
from src.processing_instruction import ProcessingAnswer
from src.repository.knowledge_repository import (
    _assignment,
    get_or_create_agent,
    save_facts,
    save_rules,
)
from src.repository.variables_repository import save_variables
from src.services.analysis import analyze_knowledge, value_key
from src.services.examples import get_example, list_examples, mock_chat
from src.services.export import export_csv_archive
from src.services.extraction import extract_knowledge
from src.services.inference import backward_inference, forward_inference
from src.services.knowledge import knowledge_snapshot
from src.services.merge_rules import merge_rules
from src.services.normalization import normalize_references
from src.services.validation import validate_answer

app = FastAPI(title="Песочница экспертных систем", version="0.2.0")


@app.exception_handler(ValueError)
def invalid_input(request: Request, error: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(KeyError)
def missing_field(request: Request, error: KeyError):
    return JSONResponse(status_code=400, content={"detail": f"Не заполнено поле: {error}"})


@app.exception_handler(IntegrityError)
def database_conflict(request: Request, error: IntegrityError):
    return JSONResponse(
        status_code=409,
        content={"detail": "Запись связана с другими данными или нарушает ограничение базы."},
    )


@app.exception_handler(RequestException)
def model_unavailable(request: Request, error: RequestException):
    return JSONResponse(
        status_code=502,
        content={
            "detail": "Локальная модель недоступна или вернула ошибку. Запустите LM Studio либо выберите учебный пример."
        },
    )


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/domains")
def domains():
    with SessionFactory() as session:
        return [
            {"id": d.id, "name": d.name, "description": d.description}
            for d in session.scalars(select(DomainsModel).order_by(DomainsModel.id))
        ]


@app.post("/api/domains", status_code=201)
def create_domain(body: NamedInput):
    name = body.name.strip()
    if not name:
        raise ValueError("Название области пустое")
    with SessionFactory.begin() as session:
        row = DomainsModel(name=name, description=body.description)
        session.add(row)
        session.flush()
        return {"id": row.id, "name": row.name, "description": row.description}


@app.post("/api/agents", status_code=201)
def create_agent(body: AgentInput):
    if not body.name.strip():
        raise ValueError("Имя специалиста пустое")
    with SessionFactory.begin() as session:
        if session.get(DomainsModel, body.domain_id) is None:
            raise ValueError("Область не найдена")
        agent = get_or_create_agent(session, body.domain_id, body.name.strip())
        if body.description is not None:
            agent.description = body.description
        return {"id": agent.id, "name": agent.name, "description": agent.description}


@app.get("/api/domains/{domain_id}/knowledge")
def knowledge(domain_id: int, agent_ids: Annotated[list[int] | None, Query()] = None):
    with SessionFactory() as session:
        return knowledge_snapshot(session, domain_id, agent_ids)


@app.get("/api/examples")
def examples():
    return [
        {"id": e["id"], "name": e["name"], "agent_name": e["agent_name"]} for e in list_examples()
    ]


@app.get("/api/examples/{key}")
def example(key: str):
    return get_example(key)


@app.post("/api/extract")
def extract(body: ExtractionInput):
    if not body.text.strip():
        raise ValueError("Текст инструкции пуст")
    if body.mode == "local":
        result = extract_knowledge(body.text)
        return {"mode": "local", "answer": result.answer, "processing": result.report}
    if not body.example_id:
        raise ValueError(
            "Для своего файла загрузите JSON-ответ или запустите модель. Мок доступен для учебных примеров."
        )
    item = get_example(body.example_id)
    if body.text != item["text"]:
        raise ValueError(
            "Текст примера изменён. Мок не анализирует произвольные изменения: используйте модель или свой JSON."
        )
    validate_answer(item["answer"], body.text)
    return {"mode": "mock", "answer": item["answer"]}


@app.post("/api/validate")
def validate(body: ValidationInput):
    prepared = normalize_references(body.answer)
    validate_answer(prepared.answer, body.text)
    return {
        "answer": prepared.answer,
        "processing": {"attempts": 0, "corrections": prepared.corrections},
    }


@app.post("/api/imports", status_code=201)
def save_import(body: ImportInput):
    filename = Path(body.file_name.replace("\\", "/")).name
    if not filename.lower().endswith(".txt"):
        raise ValueError("Ожидается текстовый файл .txt")
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / filename
        path.write_text(body.text, encoding="utf-8")
        if body.file_date:
            timestamp = datetime.fromisoformat(body.file_date).timestamp()
            os.utime(path, (timestamp, timestamp))
        return import_instruction(
            path,
            domain_id=body.domain_id,
            agent_id=body.agent_id,
            json_answer=body.answer,
        )


def _variables(session, domain_id):
    return {
        v.code: v
        for v in session.scalars(
            select(VariablesModel).where(VariablesModel.domain_id == domain_id)
        )
    }


def _agent(session, agent_id, domain_id):
    agent = session.get(AgentsModel, agent_id)
    if agent is None or agent.domain_id != domain_id:
        raise ValueError("Специалист не принадлежит выбранной области")
    return agent


@app.post("/api/domains/{domain_id}/variables", status_code=201)
def create_variable(domain_id: int, body: VariableInput):
    with SessionFactory.begin() as session:
        if session.get(DomainsModel, domain_id) is None:
            raise ValueError("Область не найдена")
        saved = save_variables(
            session,
            [{"id": body.code, "name": body.name, "type": body.type}],
            domain_id,
            None,
            body.author,
        )
        return {"id": saved[body.code].id}


@app.post("/api/domains/{domain_id}/facts", status_code=201)
def create_fact(domain_id: int, body: FactInput):
    with SessionFactory.begin() as session:
        _agent(session, body.agent_id, domain_id)
        save_facts(
            session,
            [body.model_dump()],
            _variables(session, domain_id),
            body.agent_id,
            None,
            body.author,
        )
    return {"saved": True}


@app.put("/api/domains/{domain_id}/facts/{fact_id}")
def update_fact(domain_id: int, fact_id: int, body: FactInput):
    with SessionFactory.begin() as session:
        _agent(session, body.agent_id, domain_id)
        fact = session.get(FactsModel, fact_id)
        if fact is None:
            raise ValueError("Факт не найден")
        _agent(session, fact.agent_id, domain_id)
        variable_id, value = _assignment(body.model_dump(), _variables(session, domain_id))
        fact.agent_id, fact.variable_id, fact.value = body.agent_id, variable_id, value
        fact.context_key, fact.author = body.context_key, body.author
        fact.observed_at = datetime.fromisoformat(body.observed_at) if body.observed_at else None
    return {"saved": True}


@app.post("/api/domains/{domain_id}/rules", status_code=201)
def create_rule(domain_id: int, body: RuleInput):
    with SessionFactory.begin() as session:
        _agent(session, body.agent_id, domain_id)
        save_rules(
            session,
            [body.model_dump()],
            _variables(session, domain_id),
            body.agent_id,
            None,
            body.author,
            body.quote,
        )
    return {"saved": True}


@app.post("/api/domains/{domain_id}/rules/merge", status_code=201)
def merge_rule_records(domain_id: int, body: MergeRulesInput):
    with SessionFactory.begin() as session:
        return merge_rules(
            session,
            domain_id,
            body.source_rule_ids,
            body.model_dump(exclude={"source_rule_ids"}),
        )


@app.put("/api/domains/{domain_id}/rules/{rule_id}")
def update_rule(domain_id: int, rule_id: int, body: RuleInput):
    with SessionFactory.begin() as session:
        rule = session.get(RulesModel, rule_id)
        if rule is None:
            raise ValueError("Правило не найдено")
        if rule.archived_at is not None:
            raise ValueError("Архивное правило нельзя редактировать")
        _agent(session, rule.agent_id, domain_id)
        _agent(session, body.agent_id, domain_id)
        source = session.get(SourcesModel, rule.source_id) if rule.source_id else None
        if source and source.content and body.quote not in source.content:
            raise ValueError("Цитата должна оставаться фрагментом исходного файла")
        variables = _variables(session, domain_id)
        for item in body.conditions.items + body.conclusions:
            _assignment(item.model_dump(), variables)
        rule.agent_id, rule.quote, rule.priority, rule.author = (
            body.agent_id,
            body.quote,
            body.priority,
            body.author,
        )
        rule.condition_operator = body.conditions.operator
        for model in (RuleConditionsModel, RuleConclusionsModel):
            session.execute(delete(model).where(model.rule_id == rule_id))
        for model, assignments in (
            (RuleConditionsModel, body.conditions.items),
            (RuleConclusionsModel, body.conclusions),
        ):
            for item in assignments:
                variable_id, value = _assignment(item.model_dump(), variables)
                session.add(model(rule_id=rule_id, variable_id=variable_id, value=value))
    return {"saved": True}


@app.delete("/api/domains/{domain_id}/{kind}/{record_id}")
def delete_record(domain_id: int, kind: str, record_id: int):
    models = {"facts": FactsModel, "rules": RulesModel}
    if kind not in models:
        raise ValueError("Удаление поддерживается для фактов и правил")
    with SessionFactory.begin() as session:
        row = session.get(models[kind], record_id)
        if row is None:
            raise ValueError("Запись не найдена")
        _agent(session, row.agent_id, domain_id)
        if kind == "rules" and row.archived_at is not None:
            raise ValueError("Архивное правило сохраняется для истории и не удаляется")
        if kind == "rules":
            for model in (RuleConditionsModel, RuleConclusionsModel):
                session.execute(delete(model).where(model.rule_id == record_id))
        session.delete(row)
    return {"deleted": True}


@app.get("/api/domains/{domain_id}/analysis")
def analysis(domain_id: int, agent_ids: Annotated[list[int] | None, Query()] = None):
    with SessionFactory() as session:
        return analyze_knowledge(knowledge_snapshot(session, domain_id, agent_ids))


def _run(domain_id, body, session):
    snapshot = knowledge_snapshot(session, domain_id, body.agent_ids)
    if not body.use_saved_facts:
        snapshot["facts"] = []
    kwargs = {
        "context_key": body.context_key,
        "observed_at": body.observed_at,
        "overrides": body.overrides,
    }
    if body.mode == "backward":
        if body.goal is None:
            raise ValueError("Выберите цель обратного вывода")
        result = backward_inference(snapshot, body.goal.model_dump(), **kwargs)
    else:
        result = forward_inference(snapshot, **kwargs)
    result["variables"] = snapshot["variables"]
    result["agents"] = snapshot["agents"]
    result["sources"] = snapshot["sources"]
    row = InferenceRunsModel(
        domain_id=domain_id,
        user_name=body.user_name,
        mode=body.mode,
        question=body.question,
        created_at=datetime.now(UTC),
        result=result,
    )
    session.add(row)
    session.flush()
    return {**result, "run_id": row.id}


@app.post("/api/domains/{domain_id}/inference")
def infer(domain_id: int, body: InferenceInput):
    with SessionFactory.begin() as session:
        return _run(domain_id, body, session)


@app.post("/api/domains/{domain_id}/chat")
def chat(domain_id: int, body: ChatInput):
    with SessionFactory.begin() as session:
        snapshot = knowledge_snapshot(session, domain_id, body.agent_ids)
        codes = {v["code"] for v in snapshot["variables"]}
        if body.model_mode == "local":
            instruction = json.dumps(
                {"variables": snapshot["variables"], "message": body.message},
                ensure_ascii=False,
            )
            extracted = ProcessingAnswer(
                instruction_text=instruction, system_promt=CHAT_PROMPT
            ).json_answer
        else:
            extracted = mock_chat(body.message, codes)
        facts = extracted.get("facts")
        if not isinstance(facts, list):
            raise ValueError("Модель должна вернуть массив facts")
        unrecognized = extracted.get("unrecognized", [])
        if not isinstance(unrecognized, list) or not all(
            isinstance(item, str) for item in unrecognized
        ):
            raise ValueError("Модель должна вернуть массив строк unrecognized")
        if not facts and not unrecognized:
            unrecognized = [body.message]
        overrides = dict(body.overrides)
        extracted_values = {}
        for fact in facts:
            if (
                not isinstance(fact, dict)
                or fact.get("variable") not in codes
                or "value" not in fact
            ):
                raise ValueError("Модель вернула неизвестный факт")
            code, value = fact["variable"], fact["value"]
            if code in extracted_values and value_key(extracted_values[code]) != value_key(value):
                raise ValueError(f"В сообщении разные значения {code}. Уточните состояние.")
            extracted_values[code] = value
            overrides[code] = value
        body = body.model_copy(
            update={
                "overrides": overrides,
                "question": body.message,
                "use_saved_facts": False,
            }
        )
        result = _run(domain_id, body, session)
        return {
            **result,
            "extracted_facts": facts,
            "unrecognized": unrecognized,
            "model_mode": body.model_mode,
        }


@app.get("/api/history")
def history(user_name: str, domain_id: int | None = None):
    with SessionFactory() as session:
        query = select(InferenceRunsModel).where(InferenceRunsModel.user_name == user_name)
        if domain_id is not None:
            query = query.where(InferenceRunsModel.domain_id == domain_id)
        rows = session.scalars(query.order_by(InferenceRunsModel.created_at.desc()).limit(200))
        return [
            {
                "id": r.id,
                "domain_id": r.domain_id,
                "mode": r.mode,
                "question": r.question,
                "created_at": r.created_at.replace(tzinfo=UTC).isoformat(),
                "result": r.result,
            }
            for r in rows
        ]


@app.get("/api/domains/{domain_id}/export")
def export(domain_id: int, agent_ids: Annotated[list[int] | None, Query()] = None):
    with SessionFactory() as session:
        data = export_csv_archive(knowledge_snapshot(session, domain_id, agent_ids))
    return Response(
        data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="knowledge-{domain_id}.zip"'},
    )


@app.get("/api/sources/{source_id}")
def source(source_id: int):
    with SessionFactory() as session:
        row = session.get(SourcesModel, source_id)
        if row is None:
            raise ValueError("Источник не найден")
        return {
            "file_name": row.file_name,
            "content": row.content,
            "author": row.author,
            "file_date": row.file_date.isoformat(),
            "document_date": row.document_date.isoformat() if row.document_date else None,
        }


# Vite's production bundle can be served by the same local Python process.
bundle = PROJECT_ROOT / "frontend" / "dist"
if bundle.is_dir():
    app.mount("/", StaticFiles(directory=bundle, html=True), name="frontend")
