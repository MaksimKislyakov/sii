import { ArrowDown, ArrowRight, Check, CircleAlert } from "lucide-react";
import type { RunResult } from "../../entities/knowledge/types";
import { assignmentText, variableName } from "../../entities/knowledge/format";

const statuses: Record<string, string> = {
  completed: "Вывод завершён",
  needs_clarification: "Нужно уточнение",
  proven: "Цель подтверждена правилами",
  refuted: "Получено противоположное значение цели",
  unknown: "Недостаточно данных для цели",
  conflict: "Цель содержит противоречие",
};
export function RunExplanation({ result }: { result: RunResult }) {
  const agentName = (id: number) =>
    result.agents.find((agent) => agent.id === id)?.name ?? `Специалист ${id}`;
  return (
    <div className="run-result">
      <div
        className={`result-status ${result.conflicts.length ? "warning" : ""}`}
      >
        {result.conflicts.length ? (
          <CircleAlert size={20} />
        ) : (
          <Check size={20} />
        )}
        <strong>{statuses[result.status] ?? result.status}</strong>
      </div>
      {result.goal && (
        <p>Цель: {assignmentText(result.goal, result.variables)}</p>
      )}
      {!!result.conflicts.length && (
        <div className="warning-message">
          {result.conflicts.map((item, index) => (
            <p key={index}>
              <b>{variableName(item.variable, result.variables)}.</b>{" "}
              {item.explanation}
            </p>
          ))}
        </div>
      )}
      <h3>Шаги вывода</h3>
      {!result.steps.length && (
        <p className="muted">
          Правила не сработали. Проверьте исходные факты, выбранных специалистов
          и цель.
        </p>
      )}
      <ol className="timeline">
        {result.steps.map((step) => (
          <li key={step.number}>
            <span className="step-number">{step.number}</span>
            <div>
              <h4>Применено правило №{step.rule_id}</h4>
              <small>{agentName(step.agent_id)}</small>
              <p className="quote">{step.quote}</p>
              <div className="step-assignments">
                {step.conditions.map((item, index) => (
                  <span key={index}>
                    {assignmentText(item, result.variables)}
                  </span>
                ))}
                <ArrowDown size={16} />
                {step.conclusions.map((item, index) => (
                  <b key={index}>{assignmentText(item, result.variables)}</b>
                ))}
              </div>
            </div>
          </li>
        ))}
      </ol>
      {!!result.checks?.length && (
        <details>
          <summary>
            Проверенные пути обратного вывода ({result.checks.length})
          </summary>
          {result.checks.map((check, index) => (
            <p key={index}>
              {variableName(check.variable, result.variables)}
              {check.rule_id ? ` · правило №${check.rule_id}` : ""}:{" "}
              {check.status === "matched"
                ? "условия подтверждены"
                : check.status === "cycle"
                  ? "цикл"
                  : "условия не доказаны"}
              {check.explanation ? `. ${check.explanation}` : ""}
            </p>
          ))}
        </details>
      )}
      <details>
        <summary>Рабочая память после вывода</summary>
        <div className="memory-summary">
          {Object.entries(result.memory).map(([variable, value]) => (
            <p key={variable}>
              {assignmentText({ variable, value }, result.variables)}
            </p>
          ))}
        </div>
      </details>
      <details open={!!result.communications.length}>
        <summary>
          Взаимодействие специалистов ({result.communications.length})
        </summary>
        {result.communications.length ? (
          result.communications.map((event, index) => (
            <div className="communication" key={index}>
              <span>{agentName(event.from_agent_id)}</span>
              <ArrowRight size={17} />
              <span>{agentName(event.to_agent_id)}</span>
              <small>
                Шаг {event.step}: {assignmentText(event, result.variables)}
              </small>
            </div>
          ))
        ) : (
          <p className="muted">
            В этом выводе не было передачи знаний между разными специалистами.
          </p>
        )}
      </details>
    </div>
  );
}
