import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import type {
  Agent,
  Assignment,
  Rule,
  Variable,
} from "../../entities/knowledge/types";
import { api, post } from "../../shared/api";
import { ErrorMessage, Modal, ValueInput } from "../../shared/ui";

export function AssignmentEditor({
  items,
  variables,
  onChange,
}: {
  items: Assignment[];
  variables: Variable[];
  onChange: (items: Assignment[]) => void;
}) {
  function update(index: number, patch: Partial<Assignment>) {
    onChange(
      items.map((item, i) => (i === index ? { ...item, ...patch } : item)),
    );
  }
  return (
    <div className="assignment-list">
      {items.map((item, index) => (
        <div className="assignment-row" key={index}>
          <select
            aria-label="Переменная"
            value={item.variable}
            onChange={(event) => {
              const variable = variables.find(
                (v) => v.code === event.target.value,
              )!;
              update(index, {
                variable: variable.code,
                value:
                  variable.type === "boolean"
                    ? true
                    : variable.type === "number"
                      ? 0
                      : "",
              });
            }}
          >
            {variables.map((variable) => (
              <option key={variable.code} value={variable.code}>
                {variable.name}
              </option>
            ))}
          </select>
          <ValueInput
            variable={variables.find((v) => v.code === item.variable)}
            value={item.value}
            onChange={(value) => {
              if (value !== undefined) update(index, { value });
            }}
          />
          <button
            type="button"
            className="icon-button"
            aria-label="Удалить условие"
            onClick={() => onChange(items.filter((_, i) => i !== index))}
          >
            <Trash2 size={16} />
          </button>
        </div>
      ))}
      <button
        type="button"
        className="text-button"
        disabled={!variables.length}
        onClick={() => {
          const v = variables[0];
          onChange([
            ...items,
            {
              variable: v.code,
              value: v.type === "boolean" ? true : v.type === "number" ? 0 : "",
            },
          ]);
        }}
      >
        <Plus size={14} />
        Добавить строку
      </button>
    </div>
  );
}

export function RuleEditor({
  rule,
  mergeRules,
  domainId,
  agents,
  variables,
  onClose,
  onSaved,
}: {
  rule?: Rule;
  mergeRules?: Rule[];
  domainId: number;
  agents: Agent[];
  variables: Variable[];
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const initial = rule ?? mergeRules?.[0];
  const [agentId, setAgentId] = useState(
    initial?.agent_id ?? agents[0]?.id ?? 0,
  );
  const [operator, setOperator] = useState<"and" | "or">(
    initial?.conditions.operator ?? "and",
  );
  const [conditions, setConditions] = useState<Assignment[]>(
    initial?.conditions.items ?? [],
  );
  const [conclusions, setConclusions] = useState<Assignment[]>(
    initial?.conclusions ?? [],
  );
  const [priority, setPriority] = useState(initial?.priority ?? 0);
  const [quote, setQuote] = useState(initial?.quote ?? "");
  const [author, setAuthor] = useState(initial?.author ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function save() {
    setBusy(true);
    setError("");
    const body = {
      agent_id: agentId,
      conditions: { operator, items: conditions },
      conclusions,
      quote,
      priority,
      author: author || null,
    };
    try {
      if (mergeRules) {
        await post(`/domains/${domainId}/rules/merge`, {
          ...body,
          source_rule_ids: mergeRules.map((source) => source.id),
        });
      } else if (rule)
        await api(`/domains/${domainId}/rules/${rule.id}`, {
          method: "PUT",
          body: JSON.stringify(body),
        });
      else await post(`/domains/${domainId}/rules`, body);
      await onSaved();
      onClose();
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      title={
        mergeRules
          ? "Объединение правил"
          : rule
            ? `Редактирование правила №${rule.id}`
            : "Новое правило"
      }
      onClose={onClose}
    >
      <form
        className="form-stack"
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        {mergeRules && (
          <div className="warning-message">
            <p>
              Проверьте итоговые условия и заключения. После сохранения будет
              активно только новое правило, а выбранные исходные перейдут в
              архив.
            </p>
            {mergeRules.map((source) => (
              <p key={source.id}>
                <b>Правило №{source.id}:</b> {source.quote}
              </p>
            ))}
          </div>
        )}
        <div className="form-columns">
          <label>
            Специалист
            <select
              value={agentId}
              onChange={(event) => setAgentId(Number(event.target.value))}
            >
              {agents.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {agent.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Приоритет
            <input
              type="number"
              step="1"
              value={priority}
              onChange={(event) => setPriority(Number(event.target.value))}
            />
            <small>Большее число означает более высокий приоритет</small>
          </label>
        </div>
        <label>
          ЕСЛИ
          <select
            value={operator}
            onChange={(event) =>
              setOperator(event.target.value as "and" | "or")
            }
          >
            <option value="and">Выполнены все условия (И)</option>
            <option value="or">Выполнено хотя бы одно (ИЛИ)</option>
          </select>
        </label>
        <AssignmentEditor
          items={conditions}
          variables={variables}
          onChange={setConditions}
        />
        <label>ТО</label>
        <AssignmentEditor
          items={conclusions}
          variables={variables}
          onChange={setConclusions}
        />
        <label>
          Исходная формулировка / цитата
          <textarea
            required
            value={quote}
            onChange={(event) => setQuote(event.target.value)}
          />
        </label>
        <label>
          Автор или источник
          <input
            value={author}
            onChange={(event) => setAuthor(event.target.value)}
          />
        </label>
        <ErrorMessage message={error} />
        <button
          className="primary"
          disabled={
            busy ||
            !agentId ||
            !conditions.length ||
            !conclusions.length ||
            !quote.trim()
          }
        >
          {busy
            ? "Сохранение…"
            : mergeRules
              ? "Сохранить объединённое правило"
              : "Сохранить правило"}
        </button>
      </form>
    </Modal>
  );
}
