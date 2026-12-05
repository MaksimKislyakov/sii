import { useEffect, useState } from "react";
import { CircleAlert, Check } from "lucide-react";
import { useApp } from "../app/context";
import type { Finding, Rule } from "../entities/knowledge/types";
import { api, selectionQuery } from "../shared/api";
import { EmptyState, ErrorMessage } from "../shared/ui";
import { RuleCard } from "../features/knowledge/RuleCard";
import { RuleEditor } from "../features/knowledge/RuleEditor";
import { assignmentText } from "../entities/knowledge/format";

const labels: Record<string, string> = {
  fact_conflict: "Противоречие фактов",
  rule_conflict: "Противоречие правил",
  duplicate: "Совпадающие правила",
  similar: "Похожие правила",
  unreachable_rule: "Недостижимое правило",
};
export function ConflictsPage() {
  const { domainId, knowledge, refresh } = useApp();
  const [selected, setSelected] = useState<number[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<Rule | null>(null);
  const [merging, setMerging] = useState<Rule[] | null>(null);
  const [filter, setFilter] = useState("all");
  useEffect(() => {
    setSelected([]);
    setMerging(null);
    setEditing(null);
  }, [domainId]);
  useEffect(() => {
    let cancelled = false;
    if (!domainId) return;
    setBusy(true);
    setError("");
    api<Finding[]>(`/domains/${domainId}/analysis${selectionQuery(selected)}`)
      .then((result) => {
        if (!cancelled) setFindings(result);
      })
      .catch((error) => {
        if (!cancelled) setError(error.message);
      })
      .finally(() => {
        if (!cancelled) setBusy(false);
      });
    return () => {
      cancelled = true;
    };
  }, [domainId, selected, knowledge]);
  if (!knowledge || !domainId)
    return (
      <section className="page">
        <h1>Конфликты правил</h1>
        <EmptyState>Выберите предметную область.</EmptyState>
      </section>
    );
  const visible = findings.filter(
    (item) => filter === "all" || item.severity === filter,
  );
  async function prefer(preferred: Rule, other: Rule) {
    setBusy(true);
    setError("");
    try {
      await api(`/domains/${domainId}/rules/${preferred.id}`, {
        method: "PUT",
        body: JSON.stringify({
          agent_id: preferred.agent_id,
          conditions: preferred.conditions,
          conclusions: preferred.conclusions,
          quote: preferred.quote,
          author: preferred.author,
          priority: Math.max(preferred.priority, other.priority) + 1,
        }),
      });
      await refresh();
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="page">
      <h1>Конфликты правил</h1>
      <div className="toolbar">
        <select
          aria-label="Вид проверки"
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
        >
          <option value="all">Все результаты</option>
          <option value="conflict">Противоречия</option>
          <option value="warning">Совпадения и предупреждения</option>
          <option value="info">Сходства</option>
        </select>
        <span className="muted">Без выбора проверяются все специалисты</span>
      </div>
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
      <ErrorMessage message={error} />
      {busy && <p className="muted">Проверка…</p>}
      {!busy && !visible.length && (
        <EmptyState>
          <Check size={26} />
          <p>По выбранным условиям совпадений и противоречий не найдено.</p>
        </EmptyState>
      )}
      {visible.map((finding, i) => {
        const rules = knowledge.rules.filter((rule) =>
          finding.rule_ids.includes(rule.id),
        );
        return (
          <section className="finding" key={`${finding.kind}-${i}`}>
            <h2>
              <CircleAlert
                size={20}
                className={
                  finding.severity === "conflict" ? "conflict-icon" : ""
                }
              />
              {labels[finding.kind] ?? finding.kind}
            </h2>
            <p className="muted">{finding.explanation}</p>
            {finding.fact_ids && (
              <div className="fact-conflicts">
                {knowledge.facts
                  .filter((fact) => finding.fact_ids!.includes(fact.id))
                  .map((fact) => (
                    <div key={fact.id}>
                      <b>Факт №{fact.id}</b>
                      <span>{assignmentText(fact, knowledge.variables)}</span>
                      <small>
                        {fact.context_key ?? "Контекст не указан"} ·{" "}
                        {fact.observed_at ?? "Время не указано"}
                      </small>
                    </div>
                  ))}
                <p>
                  Уточните факты в базе знаний или задайте значение только для
                  текущего запуска в консоли.
                </p>
              </div>
            )}
            <div className="comparison">
              {rules.map((rule) => (
                <RuleCard
                  key={rule.id}
                  rule={rule}
                  knowledge={knowledge}
                  onEdit={() => setEditing(rule)}
                />
              ))}
            </div>
            {rules.length === 2 && finding.kind === "rule_conflict" && (
              <div className="actions">
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => void prefer(rules[0], rules[1])}
                >
                  Приоритет варианту 1
                </button>
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => void prefer(rules[1], rules[0])}
                >
                  Приоритет варианту 2
                </button>
                <button
                  className="merge-button"
                  onClick={() => setMerging(rules)}
                >
                  Объединить вручную
                </button>
                <small>
                  Приоритет сохраняет оба правила активными. Объединение заменит
                  их одним итоговым, а исходные отправит в архив.
                </small>
              </div>
            )}
          </section>
        );
      })}
      {merging && (
        <RuleEditor
          mergeRules={merging}
          domainId={domainId}
          agents={knowledge.agents}
          variables={knowledge.variables}
          onClose={() => setMerging(null)}
          onSaved={refresh}
        />
      )}
      {editing && (
        <RuleEditor
          rule={editing}
          domainId={domainId}
          agents={knowledge.agents}
          variables={knowledge.variables}
          onClose={() => setEditing(null)}
          onSaved={refresh}
        />
      )}
    </section>
  );
}
