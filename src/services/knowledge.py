"""Read models as a portable knowledge snapshot shared by API and inference."""

from datetime import timezone

from sqlalchemy import select

from src.models.agents_model import AgentsModel
from src.models.domains_model import DomainsModel
from src.models.facts_model import FactsModel
from src.models.rule_conclusions_model import RuleConclusionsModel
from src.models.rule_conditions_model import RuleConditionsModel
from src.models.rules_model import RulesModel
from src.models.sources_model import SourcesModel
from src.models.variables_model import VariablesModel


def knowledge_snapshot(session, domain_id: int, agent_ids: list[int] | None = None):
    domain = session.get(DomainsModel, domain_id)
    if domain is None:
        raise ValueError("Предметная область не найдена")
    agents = list(
        session.scalars(
            select(AgentsModel).where(AgentsModel.domain_id == domain_id).order_by(AgentsModel.id)
        )
    )
    known_ids = {agent.id for agent in agents}
    if agent_ids is not None and not set(agent_ids) <= known_ids:
        raise ValueError("Выбран агент из другой предметной области")
    selected = known_ids if agent_ids is None else set(agent_ids)
    variables = list(
        session.scalars(
            select(VariablesModel)
            .where(VariablesModel.domain_id == domain_id)
            .order_by(VariablesModel.id)
        )
    )
    codes = {variable.id: variable.code for variable in variables}
    all_rules = list(
        session.scalars(
            select(RulesModel).where(RulesModel.agent_id.in_(selected)).order_by(RulesModel.id)
        )
    )
    rules = [rule for rule in all_rules if rule.archived_at is None]
    archived_rules = [rule for rule in all_rules if rule.archived_at is not None]
    rule_ids = [rule.id for rule in all_rules]
    conditions = list(
        session.scalars(
            select(RuleConditionsModel)
            .where(RuleConditionsModel.rule_id.in_(rule_ids))
            .order_by(RuleConditionsModel.id)
        )
    )
    conclusions = list(
        session.scalars(
            select(RuleConclusionsModel)
            .where(RuleConclusionsModel.rule_id.in_(rule_ids))
            .order_by(RuleConclusionsModel.id)
        )
    )

    def assignments(items, rule_id):
        return [
            {"variable": codes[item.variable_id], "value": item.value}
            for item in items
            if item.rule_id == rule_id
        ]

    def serialize_rule(r):
        return {
            "id": r.id,
            "agent_id": r.agent_id,
            "source_id": r.source_id,
            "quote": r.quote,
            "priority": r.priority,
            "author": r.author,
            "archived_at": r.archived_at.replace(tzinfo=timezone.utc).isoformat()
            if r.archived_at
            else None,
            "superseded_by_id": r.superseded_by_id,
            "conditions": {
                "operator": r.condition_operator,
                "items": assignments(conditions, r.id),
            },
            "conclusions": assignments(conclusions, r.id),
        }

    return {
        "domain": {
            "id": domain.id,
            "name": domain.name,
            "description": domain.description,
        },
        "agents": [
            {"id": agent.id, "name": agent.name, "description": agent.description}
            for agent in agents
            if agent.id in selected
        ],
        "sources": [
            {
                "id": source.id,
                "file_name": source.file_name,
                "file_date": source.file_date.isoformat(),
                "author": source.author,
                "document_date": source.document_date.isoformat() if source.document_date else None,
            }
            for source in session.scalars(
                select(SourcesModel)
                .where(SourcesModel.domain_id == domain_id)
                .order_by(SourcesModel.id)
            )
        ],
        "variables": [
            {
                "id": v.id,
                "code": v.code,
                "name": v.name,
                "type": v.value_type,
                "source_id": v.source_id,
                "author": v.author,
            }
            for v in variables
        ],
        "facts": [
            {
                "id": f.id,
                "agent_id": f.agent_id,
                "source_id": f.source_id,
                "variable": codes[f.variable_id],
                "value": f.value,
                "context_key": f.context_key,
                "observed_at": f.observed_at.isoformat() if f.observed_at else None,
                "author": f.author,
            }
            for f in session.scalars(
                select(FactsModel).where(FactsModel.agent_id.in_(selected)).order_by(FactsModel.id)
            )
        ],
        "rules": [serialize_rule(r) for r in rules],
        "archived_rules": [serialize_rule(r) for r in archived_rules],
    }
