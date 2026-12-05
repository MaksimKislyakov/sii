from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NamedInput(StrictInput):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class AgentInput(NamedInput):
    domain_id: int


class ExtractionInput(StrictInput):
    text: str = Field(min_length=1, max_length=500000)
    example_id: str | None = None
    mode: Literal["mock", "local"] = "mock"


class ImportInput(StrictInput):
    text: str = Field(min_length=1, max_length=500000)
    file_name: str = Field(min_length=1, max_length=200)
    file_date: str | None = None
    domain_id: int
    agent_id: int
    answer: dict[str, Any]


class Assignment(StrictInput):
    variable: str
    value: Any


class Conditions(StrictInput):
    operator: Literal["and", "or"]
    items: list[Assignment] = Field(min_length=1, max_length=100)


class RuleInput(StrictInput):
    agent_id: int
    conditions: Conditions
    conclusions: list[Assignment] = Field(min_length=1, max_length=100)
    priority: int = Field(default=0, strict=True)
    quote: str = Field(min_length=1)
    author: str | None = None


class MergeRulesInput(RuleInput):
    source_rule_ids: list[int] = Field(min_length=2, max_length=100)


class VariableInput(StrictInput):
    code: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    name: str = Field(min_length=1)
    type: Literal["boolean", "number", "string"]
    author: str | None = None


class FactInput(StrictInput):
    agent_id: int
    variable: str
    value: Any
    context_key: str | None = None
    observed_at: str | None = None
    author: str | None = None


class InferenceInput(StrictInput):
    agent_ids: list[int] | None = None
    mode: Literal["forward", "backward"] = "forward"
    context_key: str | None = None
    observed_at: str | None = None
    overrides: dict[str, Any] = Field(default_factory=dict)
    goal: Assignment | None = None
    user_name: str = Field(default="Гость", min_length=1, max_length=200)
    question: str | None = None
    use_saved_facts: bool = True


class ChatInput(InferenceInput):
    message: str = Field(min_length=1, max_length=10000)
    model_mode: Literal["mock", "local"] = "mock"


class ValidationInput(StrictInput):
    text: str = Field(min_length=1, max_length=500000)
    answer: dict[str, Any]
