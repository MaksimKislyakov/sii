import { useEffect, useState } from "react";
import { Play } from "lucide-react";
import { useApp } from "../app/context";
import type { RunResult, Value } from "../entities/knowledge/types";
import { post } from "../shared/api";
import { EmptyState, ErrorMessage, ValueInput } from "../shared/ui";
import { WorkingMemory } from "../features/inference/WorkingMemory";
import { RunExplanation } from "../features/inference/RunExplanation";

export function ConsolePage() {
  const { domainId, knowledge, identity } = useApp();
  const [mode, setMode] = useState<"forward" | "backward">("forward");
  const [values, setValues] = useState<Record<string, Value>>({});
  const [result, setResult] = useState<RunResult | null>(null);
  const [goal, setGoal] = useState("");
  const [goalValue, setGoalValue] = useState<Value | undefined>(true);
  const [context, setContext] = useState("");
  const [saved, setSaved] = useState(true);
  const [selected, setSelected] = useState<number[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    setValues({});
    setResult(null);
    setGoal("");
    setSelected([]);
    setContext("");
    setError("");
  }, [domainId]);
  if (!knowledge || !domainId)
    return (
      <section className="page">
        <h1>Тестовая консоль</h1>
        <EmptyState>Выберите предметную область и загрузите знания.</EmptyState>
      </section>
    );
  const contexts = [
    ...new Set(
      knowledge.facts.map((f) =>
        JSON.stringify([f.context_key, f.observed_at]),
      ),
    ),
  ];
  async function run() {
    setBusy(true);
    setError("");
    try {
      const [context_key, observed_at] = context
        ? JSON.parse(context)
        : [null, null];
      setResult(
        await post<RunResult>(`/domains/${domainId}/inference`, {
          mode,
          agent_ids: selected.length ? selected : null,
          context_key,
          observed_at,
          overrides: values,
          goal:
            mode === "backward" ? { variable: goal, value: goalValue } : null,
          user_name: identity!.name,
          use_saved_facts: saved,
        }),
      );
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="page console-page">
      <div className="tabs inference-tabs">
        <button
          className={mode === "forward" ? "selected" : ""}
          onClick={() => {
            setMode("forward");
            setResult(null);
          }}
        >
          Прямой вывод
        </button>
        <button
          className={mode === "backward" ? "selected" : ""}
          onClick={() => {
            setMode("backward");
            setResult(null);
          }}
        >
          Обратный вывод
        </button>
      </div>
      <div className="console-grid">
        <div className="console-output">
          <h1>Тестовая консоль</h1>
          <div className="agent-chips">
            {knowledge.agents.map((agent) => (
              <label
                key={agent.id}
                className={selected.includes(agent.id) ? "selected" : ""}
              >
                <input
                  type="checkbox"
                  checked={selected.includes(agent.id)}
                  onChange={(event) =>
                    setSelected(
                      event.target.checked
                        ? [...selected, agent.id]
                        : selected.filter((id) => id !== agent.id),
                    )
                  }
                />
                {agent.name}
              </label>
            ))}
          </div>
          <small className="muted">
            Без выбора используются все специалисты области
          </small>
          <ErrorMessage message={error} />
          {result ? (
            <RunExplanation result={result} />
          ) : (
            <EmptyState>
              Задайте исходные факты и запустите вывод.
              <br />
              Результаты и объяснение появятся здесь.
            </EmptyState>
          )}
        </div>
        <aside className="working-memory">
          <h2>Рабочая память</h2>
          <WorkingMemory
            variables={knowledge.variables}
            values={values}
            onChange={setValues}
          />
          <label className="check-label">
            <input
              type="checkbox"
              checked={saved}
              onChange={(event) => setSaved(event.target.checked)}
            />
            Использовать сохранённые факты
          </label>
          {saved && contexts.length > 0 && (
            <label>
              Контекст и время
              <select
                value={context}
                onChange={(event) => setContext(event.target.value)}
              >
                <option value="">
                  {contexts.length === 1
                    ? "Единственный контекст"
                    : "Выберите контекст"}
                </option>
                {contexts.map((item) => {
                  const [key, time] = JSON.parse(item);
                  return (
                    <option key={item} value={item}>
                      {key ?? "Без контекста"} · {time ?? "Время не указано"}
                    </option>
                  );
                })}
              </select>
            </label>
          )}
          <small>
            Добавленные значения уточняют факты только для текущего запуска.
            База знаний не изменяется.
          </small>
          {mode === "backward" && (
            <div className="goal-editor">
              <h3>Проверяемая цель</h3>
              <select
                aria-label="Цель"
                value={goal}
                onChange={(event) => {
                  setGoal(event.target.value);
                  const v = knowledge.variables.find(
                    (v) => v.code === event.target.value,
                  );
                  setGoalValue(
                    v?.type === "number" ? 0 : v?.type === "string" ? "" : true,
                  );
                }}
              >
                <option value="">Выберите цель</option>
                {knowledge.variables.map((v) => (
                  <option key={v.code} value={v.code}>
                    {v.name}
                  </option>
                ))}
              </select>
              <ValueInput
                variable={knowledge.variables.find((v) => v.code === goal)}
                value={goalValue}
                onChange={setGoalValue}
              />
            </div>
          )}
          <button
            className="primary run-button"
            disabled={
              busy ||
              !knowledge.rules.length ||
              (mode === "backward" && (!goal || goalValue === undefined))
            }
            onClick={() => void run()}
          >
            <Play size={16} />
            {busy ? "Выполняется…" : "Запустить логический вывод"}
          </button>
        </aside>
      </div>
    </section>
  );
}
