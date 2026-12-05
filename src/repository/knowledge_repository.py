from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.agents_model import AgentsModel
from src.models.facts_model import FactsModel
from src.models.rule_conditions_model import RuleConditionsModel
from src.models.rule_conclusions_model import RuleConclusionsModel
from src.models.rules_model import RulesModel


def get_or_create_agent(session: Session, domain_id: int, name: str) -> AgentsModel:
    name = name.strip()
    if not name:
        raise ValueError("Имя агента пустое")
    agent = session.scalar(
        select(AgentsModel)
        .where(AgentsModel.domain_id == domain_id, AgentsModel.name == name)
        .order_by(AgentsModel.id)
    )
    if agent is None:
        agent = AgentsModel(domain_id=domain_id, name=name)
        session.add(agent)
        session.flush()
    return agent


def _assignment(item: dict, variables: dict) -> tuple[int, bool | int | float | str]:
    code = item["variable"]
    if code not in variables:
        raise ValueError(f"Не объявлена переменная: {code}")
    variable, value = variables[code], item["value"]
    valid = {
        "boolean": type(value) is bool,
        "number": type(value) in (int, float),
        "string": isinstance(value, str),
    }
    if not valid[variable.value_type]:
        raise ValueError(f"Значение {code} не соответствует типу {variable.value_type}")
    return variable.id, value


def save_facts(session, items, variables, agent_id, source_id, author):
    for item in items:
        variable_id, value = _assignment(item, variables)
        observed_at = item.get("observed_at")
        session.add(
            FactsModel(
                agent_id=agent_id,
                source_id=source_id,
                variable_id=variable_id,
                value=value,
                context_key=item.get("context_key"),
                observed_at=datetime.fromisoformat(observed_at) if observed_at else None,
                author=item.get("author", author),
            )
        )


def save_rules(session, items, variables, agent_id, source_id, author, instruction_text):
    saved = []
    for item in items:
        conditions, conclusions = item["conditions"], item["conclusions"]
        operator, quote = conditions["operator"], item["quote"]
        if operator not in {"and", "or"}:
            raise ValueError("Оператор условий должен быть and или or")
        if not conditions["items"] or not conclusions:
            raise ValueError("Правило должно содержать условия и заключения")
        if not isinstance(quote, str) or not quote or quote not in instruction_text:
            raise ValueError("Цитата правила отсутствует в исходном тексте")
        priority = item.get("priority")
        if priority is None:
            priority = 0
        if type(priority) is not int:
            raise ValueError("Приоритет правила должен быть целым числом")
        rule = RulesModel(
            agent_id=agent_id,
            source_id=source_id,
            quote=quote,
            condition_operator=operator,
            priority=priority,
            author=item.get("author", author),
        )
        session.add(rule)
        session.flush()
        saved.append(rule)
        for model, assignments in (
            (RuleConditionsModel, conditions["items"]),
            (RuleConclusionsModel, conclusions),
        ):
            for assignment in assignments:
                variable_id, value = _assignment(assignment, variables)
                session.add(model(rule_id=rule.id, variable_id=variable_id, value=value))

    return saved
