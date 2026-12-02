from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.variables_model import VariablesModel


def _normalized_name(name: str) -> str:
    return " ".join(name.casefold().split())


def save_variables(
    session: Session,
    items: list[dict],
    domain_id: int,
    source_id: int,
    author: str | None,
) -> dict[str, VariablesModel]:
    existing = list(
        session.scalars(
            select(VariablesModel).where(VariablesModel.domain_id == domain_id)
        )
    )
    by_code = {variable.code: variable for variable in existing}
    result = {}
    for item in items:
        code, name, value_type = item["id"], item["name"], item["type"]
        if not all(isinstance(value, str) and value.strip() for value in (code, name)):
            raise ValueError("У переменной должны быть непустые id и name")
        if value_type not in {"boolean", "number", "string"}:
            raise ValueError(f"Неизвестный тип переменной: {value_type}")
        if code in result:
            raise ValueError(f"Переменная объявлена повторно: {code}")
        variable = by_code.get(code)
        if variable is not None:
            same_name = _normalized_name(variable.name) == _normalized_name(name)
            if variable.value_type != value_type or not same_name:
                raise ValueError(f"Код {code} уже занят переменной с другим названием или типом")
        else:
            matches = [
                variable
                for variable in existing
                if variable.value_type == value_type
                and _normalized_name(variable.name) == _normalized_name(name)
            ]
            if len(matches) > 1:
                raise ValueError(f"Найдено несколько переменных с названием: {name}")
            variable = matches[0] if matches else None
            if variable is None:
                variable = VariablesModel(
                    domain_id=domain_id, source_id=source_id, code=code,
                    name=name, value_type=value_type, author=item.get("author", author),
                )
                session.add(variable)
                session.flush()
                existing.append(variable)
        by_code[code] = variable
        result[code] = variable
    return result
