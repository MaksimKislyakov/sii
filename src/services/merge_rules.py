"""Create the replacement and archive its originals in the caller's transaction."""

from datetime import datetime, timezone

from sqlalchemy import select, update

from src.models.agents_model import AgentsModel
from src.models.rules_model import RulesModel
from src.models.variables_model import VariablesModel
from src.repository.knowledge_repository import save_rules


def merge_rules(session, domain_id, source_rule_ids, replacement):
    ids = set(source_rule_ids)
    if len(ids) < 2 or len(ids) != len(source_rule_ids):
        raise ValueError("Выберите минимум два разных исходных правила")
    originals = list(
        session.scalars(
            select(RulesModel)
            .join(AgentsModel, RulesModel.agent_id == AgentsModel.id)
            .where(AgentsModel.domain_id == domain_id, RulesModel.id.in_(ids))
            .with_for_update()
        )
    )
    if len(originals) != len(ids):
        raise ValueError("Исходные правила не найдены в выбранной области")
    if any(rule.archived_at is not None for rule in originals):
        raise ValueError("Правила уже объединены или находятся в архиве. Обновите список")
    agent = session.get(AgentsModel, replacement["agent_id"])
    if agent is None or agent.domain_id != domain_id:
        raise ValueError("Специалист не принадлежит выбранной области")
    variables = {
        variable.code: variable
        for variable in session.scalars(
            select(VariablesModel).where(VariablesModel.domain_id == domain_id)
        )
    }
    merged = save_rules(
        session,
        [replacement],
        variables,
        agent.id,
        None,
        replacement.get("author"),
        replacement["quote"],
    )[0]
    result = session.execute(
        update(RulesModel)
        .where(RulesModel.id.in_(ids), RulesModel.archived_at.is_(None))
        .values(archived_at=datetime.now(timezone.utc), superseded_by_id=merged.id)
    )
    if result.rowcount != len(ids):
        raise ValueError("Состояние правил изменилось. Обновите список и повторите объединение")
    session.flush()
    return {"id": merged.id, "archived_rule_ids": sorted(ids)}
