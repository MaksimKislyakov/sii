import argparse
import json
from datetime import date
from pathlib import Path

from requests import RequestException
from sqlalchemy.exc import SQLAlchemyError

from src.core.db import SessionFactory
from src.models.agents_model import AgentsModel
from src.models.domains_model import DomainsModel
from src.processing_instruction import decode_model_answer
from src.repository.domain_repository import get_or_create_domain
from src.repository.knowledge_repository import get_or_create_agent, save_facts, save_rules
from src.repository.source_repository import create_source
from src.repository.variables_repository import save_variables
from src.services.extraction import extract_validated_instruction
from src.services.normalization import normalize_references
from src.services.validation import validate_answer


def import_instruction(
    file_path: str | Path,
    *,
    domain_id: int | None = None,
    domain_name: str | None = None,
    agent_id: int | None = None,
    agent_name: str | None = None,
    json_answer: str | dict | None = None,
    session_factory=SessionFactory,
    extractor=extract_validated_instruction,
) -> dict:
    """Обрабатывает текстовый файл и сохраняет знания одной транзакцией."""
    path = Path(file_path).expanduser().resolve()
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        raise ValueError("Файл инструкции пуст")
    if domain_id is not None and domain_name is not None:
        raise ValueError("Передай domain_id или domain_name, а не оба параметра")
    if agent_id is not None and agent_name is not None:
        raise ValueError("Передай agent_id или agent_name, а не оба параметра")
    if json_answer is None:
        knowledge = extractor(text)
    else:
        knowledge = decode_model_answer(json_answer)
    knowledge = normalize_references(knowledge).answer
    validate_answer(knowledge, text)
    for key in ("variables", "facts", "rules"):
        if not isinstance(knowledge.get(key), list):
            raise ValueError(f"Ответ должен содержать массив {key}")
    metadata = knowledge.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("metadata должна быть объектом")
    for key in ("domain_name", "domain_description", "author", "document_date"):
        if metadata.get(key) is not None and not isinstance(metadata[key], str):
            raise ValueError(f"metadata.{key} должна быть строкой или null")
    author = metadata.get("author")
    document_date = metadata.get("document_date")
    if document_date:
        document_date = date.fromisoformat(document_date)
    else:
        document_date = None
    unprocessed = knowledge.get("unprocessed_fragments", [])
    if not isinstance(unprocessed, list):
        raise ValueError("unprocessed_fragments должна быть массивом")
    with session_factory.begin() as session:
        agent = session.get(AgentsModel, agent_id) if agent_id is not None else None
        if agent_id is not None and agent is None:
            raise ValueError("Агент не найден")
        if agent is not None and domain_id is None and domain_name is None:
            domain_id = agent.domain_id
        if domain_id is not None:
            domain = session.get(DomainsModel, domain_id)
            if domain is None:
                raise ValueError("Предметная область не найдена")
        else:
            name = domain_name or metadata.get("domain_name") or path.stem
            domain = get_or_create_domain(session, name, metadata.get("domain_description"))
        if agent is None:
            agent = get_or_create_agent(session, domain.id, agent_name or path.stem)
        if agent.domain_id != domain.id:
            raise ValueError("Агент принадлежит другой предметной области")
        source = create_source(session, path, domain.id, author, document_date)
        variables = save_variables(session, knowledge["variables"], domain.id, source.id, author)
        save_facts(session, knowledge["facts"], variables, agent.id, source.id, author)
        save_rules(session, knowledge["rules"], variables, agent.id, source.id, author, text)
        result = {
            "domain_id": domain.id,
            "agent_id": agent.id,
            "source_id": source.id,
            "variable_ids": {code: variable.id for code, variable in variables.items()},
            "facts_saved": len(knowledge["facts"]),
            "rules_saved": len(knowledge["rules"]),
            "unprocessed_fragments": unprocessed,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description="Импорт знаний из текстового файла")
    parser.add_argument("file", type=Path, help="Путь к текстовому файлу UTF-8")
    domains = parser.add_mutually_exclusive_group()
    domains.add_argument("--domain-id", type=int)
    domains.add_argument("--domain-name")
    agents = parser.add_mutually_exclusive_group()
    agents.add_argument("--agent-id", type=int)
    agents.add_argument("--agent-name")
    parser.add_argument("--answer-json", type=Path, help="Готовый JSON вместо запроса к модели")
    args = parser.parse_args()
    try:
        answer = args.answer_json.read_text(encoding="utf-8-sig") if args.answer_json else None
        result = import_instruction(
            args.file,
            domain_id=args.domain_id,
            domain_name=args.domain_name,
            agent_id=args.agent_id,
            agent_name=args.agent_name,
            json_answer=answer,
        )
    except (ValueError, KeyError, OSError, RequestException, SQLAlchemyError) as error:
        parser.exit(1, f"Ошибка импорта: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
