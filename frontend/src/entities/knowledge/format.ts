import type { Assignment, Rule, Variable } from "./types";

export function displayValue(value: unknown): string {
  return value === true
    ? "Да"
    : value === false
      ? "Нет"
      : String(value ?? "Неизвестно");
}

export function variableName(code: string, variables: Variable[]): string {
  return variables.find((variable) => variable.code === code)?.name ?? code;
}

export function assignmentText(
  item: Assignment,
  variables: Variable[],
): string {
  return `${variableName(item.variable, variables)}: ${displayValue(item.value)}`;
}

export function ruleText(rule: Rule, variables: Variable[]): string {
  const joiner = rule.conditions.operator === "and" ? " И " : " ИЛИ ";
  return `ЕСЛИ ${rule.conditions.items.map((item) => assignmentText(item, variables)).join(joiner)} → ТО ${rule.conclusions.map((item) => assignmentText(item, variables)).join("; ")}`;
}
