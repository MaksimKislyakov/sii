import { useState } from "react";
import { MoreVertical, Search, Download, Plus } from "lucide-react";
import { useApp } from "../app/context";
import type { Fact, Rule, Value, Variable } from "../entities/knowledge/types";
import { assignmentText, ruleText } from "../entities/knowledge/format";
import { api, post } from "../shared/api";
import { EmptyState, ErrorMessage, Modal, ValueInput } from "../shared/ui";
import { RuleEditor } from "../features/knowledge/RuleEditor";

type Row = {
  key: string;
  id: number;
  kind: "rules" | "facts" | "variables";
  label: string;
  text: string;
  author: string | null;
  source_id: number | null;
  agent_id?: number;
  record: Rule | Fact | Variable;
};
export function KnowledgePage() {
  const { domainId, knowledge, refresh, loading } = useApp();
  const [search, setSearch] = useState("");
  const [kind, setKind] = useState("all");
  const [view, setView] = useState<"active" | "archive">("active");
  const [agent, setAgent] = useState("");
  const [variableFilter, setVariableFilter] = useState("");
  const [usage, setUsage] = useState("any");
  const [editing, setEditing] = useState<Rule | "new" | null>(null);
  const [deleting, setDeleting] = useState<Row | null>(null);
  const [create, setCreate] = useState<"fact" | "variable" | null>(null);
  const [factEdit, setFactEdit] = useState<Fact | null>(null);
  const [sourceText, setSourceText] = useState<{
    file_name: string;
    content: string | null;
    author?: string | null;
    file_date?: string;
    document_date?: string | null;
  } | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (!knowledge || !domainId)
    return (
      <section className="page">
        <h1>База знаний</h1>
        <EmptyState>
          {loading
            ? "Загрузка…"
            : "Выберите предметную область или создайте её в верхней панели."}
        </EmptyState>
      </section>
    );
  const rows: Row[] = [
    ...(view === "archive"
      ? (knowledge.archived_rules ?? [])
      : knowledge.rules
    ).map((rule) => ({
      key: `r${rule.id}`,
      id: rule.id,
      kind: "rules" as const,
      label: "Правило",
      text: ruleText(rule, knowledge.variables),
      author: rule.author,
      source_id: rule.source_id,
      agent_id: rule.agent_id,
      record: rule,
    })),
    ...(view === "archive" ? [] : knowledge.facts).map((fact) => ({
      key: `f${fact.id}`,
      id: fact.id,
      kind: "facts" as const,
      label: "Факт",
      text: `${assignmentText(fact, knowledge.variables)}${fact.context_key ? ` · ${fact.context_key}` : ""}${fact.observed_at ? ` · ${fact.observed_at}` : ""}`,
      author: fact.author,
      source_id: fact.source_id,
      agent_id: fact.agent_id,
      record: fact,
    })),
    ...(view === "archive" ? [] : knowledge.variables).map((variable) => ({
      key: `v${variable.id}`,
      id: variable.id,
      kind: "variables" as const,
      label: "Переменная",
      text: `${variable.name} · ${variable.code} · ${variable.type}`,
      author: variable.author,
      source_id: variable.source_id,
      agent_id: undefined,
      record: variable,
    })),
  ].filter((row) => {
    if (kind !== "all" && row.kind !== kind) return false;
    if (agent && row.agent_id !== undefined && row.agent_id !== Number(agent))
      return false;
    if (
      search &&
      !`${row.text} ${row.author ?? ""}`
        .toLocaleLowerCase()
        .includes(search.toLocaleLowerCase())
    )
      return false;
    if (variableFilter) {
      if (row.kind !== "rules") return false;
      const rule = row.record as Rule;
      const reads = rule.conditions.items.some(
        (item) => item.variable === variableFilter,
      );
      const writes = rule.conclusions.some(
        (item) => item.variable === variableFilter,
      );
      if (
        !(usage === "read"
          ? reads
          : usage === "write"
            ? writes
            : reads || writes)
      )
        return false;
    }
    return true;
  });
  async function remove() {
    setBusy(true);
    try {
      await api(`/domains/${domainId}/${deleting!.kind}/${deleting!.id}`, {
        method: "DELETE",
      });
      setDeleting(null);
      await refresh();
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function openSource(id: number) {
    try {
      setSourceText(await api(`/sources/${id}`));
    } catch (error) {
      setError((error as Error).message);
    }
  }
  return (
    <section className="page">
      <div className="page-heading">
        <h1>База знаний</h1>
        <a
          className="text-button"
          href={`/api/domains/${domainId}/export${agent ? `?agent_ids=${agent}` : ""}`}
        >
          <Download size={16} />
          Выгрузить CSV
        </a>
      </div>
      <div className="toolbar">
        <select
          aria-label="Состояние правил"
          value={view}
          onChange={(event) => {
            setView(event.target.value as "active" | "archive");
            setKind("all");
          }}
        >
          <option value="active">Активные записи</option>
          <option value="archive">Архив правил</option>
        </select>
        <label className="search-field">
          <Search size={19} />
          <input
            aria-label="Поиск"
            placeholder="Поиск"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <select
          aria-label="Специалист"
          value={agent}
          onChange={(event) => setAgent(event.target.value)}
        >
          <option value="">Все специалисты</option>
          {knowledge.agents.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
        <select
          aria-label="Тип записи"
          value={kind}
          onChange={(event) => setKind(event.target.value)}
        >
          <option value="all">Все типы</option>
          <option value="rules">Правила</option>
          <option value="facts">Факты</option>
          <option value="variables">Переменные</option>
        </select>
      </div>
      <div className="toolbar secondary-toolbar">
        <select
          aria-label="Поиск по переменной"
          value={variableFilter}
          onChange={(event) => setVariableFilter(event.target.value)}
        >
          <option value="">Правила по переменной</option>
          {knowledge.variables.map((v) => (
            <option key={v.code} value={v.code}>
              {v.name}
            </option>
          ))}
        </select>
        {variableFilter && (
          <select
            aria-label="Обращение к переменной"
            value={usage}
            onChange={(event) => setUsage(event.target.value)}
          >
            <option value="any">Чтение и изменение</option>
            <option value="read">Только чтение</option>
            <option value="write">Только изменение</option>
          </select>
        )}
        <div className="spacer" />
        <button className="text-button" onClick={() => setCreate("variable")}>
          <Plus size={14} />
          Переменная
        </button>
        <button
          className="text-button"
          disabled={!knowledge.agents.length || !knowledge.variables.length}
          onClick={() => setCreate("fact")}
        >
          <Plus size={14} />
          Факт
        </button>
        <button
          className="text-button"
          disabled={!knowledge.agents.length || !knowledge.variables.length}
          onClick={() => setEditing("new")}
        >
          <Plus size={14} />
          Правило
        </button>
      </div>
      {view === "archive" && (
        <p className="muted">
          Архивные правила сохраняются для истории и не участвуют в выводе и
          проверке конфликтов.
        </p>
      )}
      <ErrorMessage message={error} />
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Тип</th>
              <th>Содержание</th>
              <th>Автор</th>
              <th>Источник</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.key}>
                <td className="muted">{row.id}</td>
                <td>
                  <span className={`tag ${row.kind}`}>{row.label}</span>
                </td>
                <td>
                  <div className="table-content" title={row.text}>
                    {row.text}
                  </div>
                  {row.kind === "rules" && (row.record as Rule).archived_at && (
                    <small className="archive-note">
                      В архиве · заменено правилом №
                      {(row.record as Rule).superseded_by_id} ·{" "}
                      {new Date(
                        (row.record as Rule).archived_at!,
                      ).toLocaleString("ru")}
                    </small>
                  )}
                  {row.agent_id && (
                    <small>
                      {
                        knowledge.agents.find(
                          (item) => item.id === row.agent_id,
                        )?.name
                      }
                    </small>
                  )}
                </td>
                <td>{row.author ?? "Не указан"}</td>
                <td>
                  {row.source_id ? (
                    <button
                      className="source-link"
                      onClick={() => void openSource(row.source_id!)}
                    >
                      {knowledge.sources.find(
                        (source) => source.id === row.source_id,
                      )?.file_name ?? "Источник"}
                    </button>
                  ) : (
                    "Ручной ввод"
                  )}
                </td>
                <td>
                  {row.kind !== "variables" &&
                    !(
                      row.kind === "rules" && (row.record as Rule).archived_at
                    ) && (
                      <details className="row-menu">
                        <summary aria-label="Действия">
                          <MoreVertical size={18} />
                        </summary>
                        <div>
                          <button
                            onClick={() =>
                              row.kind === "rules"
                                ? setEditing(row.record as Rule)
                                : setFactEdit(row.record as Fact)
                            }
                          >
                            Редактировать
                          </button>
                          <button
                            className="danger-text"
                            onClick={() => setDeleting(row)}
                          >
                            Удалить
                          </button>
                        </div>
                      </details>
                    )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && (
        <EmptyState>
          {view === "archive"
            ? "Архивных правил не найдено. Они появятся после объединения."
            : "Записи не найдены. Загрузите инструкцию или измените фильтры."}
        </EmptyState>
      )}
      <p className="table-caption">Записей: {rows.length}</p>
      {editing && (
        <RuleEditor
          rule={editing === "new" ? undefined : editing}
          domainId={domainId}
          agents={knowledge.agents}
          variables={knowledge.variables}
          onClose={() => setEditing(null)}
          onSaved={refresh}
        />
      )}
      {deleting && (
        <Modal title="Удалить запись?" onClose={() => setDeleting(null)}>
          <p>{deleting.text}</p>
          <p className="muted">
            Изменение повлияет на последующие запуски вывода. Старые результаты
            сохранятся в истории.
          </p>
          <div className="actions">
            <button className="outline" onClick={() => setDeleting(null)}>
              Отмена
            </button>
            <button
              className="danger"
              disabled={busy}
              onClick={() => void remove()}
            >
              Удалить
            </button>
          </div>
        </Modal>
      )}
      {(create || factEdit) && (
        <RecordForm
          domainId={domainId}
          kind={create ?? "fact"}
          fact={factEdit ?? undefined}
          onClose={() => {
            setCreate(null);
            setFactEdit(null);
          }}
          onSaved={refresh}
        />
      )}
      {sourceText && (
        <Modal title={sourceText.file_name} onClose={() => setSourceText(null)}>
          <dl className="source-metadata">
            <dt>Автор / источник</dt>
            <dd>{sourceText.author ?? "Не указан"}</dd>
            <dt>Дата документа</dt>
            <dd>{sourceText.document_date ?? "Не указана"}</dd>
            <dt>Дата файла</dt>
            <dd>{sourceText.file_date ?? "Не указана"}</dd>
          </dl>
          <pre className="source-text">
            {sourceText.content ??
              "Текст этого источника не был сохранён при старом импорте."}
          </pre>
        </Modal>
      )}
    </section>
  );
}

function RecordForm({
  domainId,
  kind,
  fact,
  onClose,
  onSaved,
}: {
  domainId: number;
  kind: "fact" | "variable";
  fact?: Fact;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { knowledge } = useApp();
  const k = knowledge!;
  const [code, setCode] = useState(
    fact?.variable ?? (kind === "variable" ? "" : (k.variables[0]?.code ?? "")),
  );
  const [name, setName] = useState("");
  const [type, setType] = useState("boolean");
  const [value, setValue] = useState<Value | undefined>(fact?.value ?? true);
  const [agent, setAgent] = useState(fact?.agent_id ?? k.agents[0]?.id ?? 0);
  const [author, setAuthor] = useState(fact?.author ?? "");
  const [context, setContext] = useState(fact?.context_key ?? "");
  const [observed, setObserved] = useState(fact?.observed_at ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function save() {
    setBusy(true);
    setError("");
    try {
      if (kind === "variable")
        await post(`/domains/${domainId}/variables`, {
          code,
          name,
          type,
          author: author || null,
        });
      else {
        const body = {
          agent_id: agent,
          variable: code,
          value,
          context_key: context || null,
          observed_at: observed || null,
          author: author || null,
        };
        if (fact)
          await api(`/domains/${domainId}/facts/${fact.id}`, {
            method: "PUT",
            body: JSON.stringify(body),
          });
        else await post(`/domains/${domainId}/facts`, body);
      }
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
        kind === "variable"
          ? "Новая переменная"
          : fact
            ? "Редактирование факта"
            : "Новый факт"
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
        {kind === "variable" ? (
          <>
            <label>
              Код
              <input
                required
                pattern="[a-z][a-z0-9_]*"
                value={code}
                onChange={(event) => setCode(event.target.value)}
              />
            </label>
            <label>
              Название
              <input
                required
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
            </label>
            <label>
              Тип
              <select
                value={type}
                onChange={(event) => setType(event.target.value)}
              >
                <option value="boolean">Да / Нет</option>
                <option value="number">Число</option>
                <option value="string">Текст</option>
              </select>
            </label>
          </>
        ) : (
          <>
            <label>
              Специалист
              <select
                value={agent}
                onChange={(event) => setAgent(Number(event.target.value))}
              >
                {k.agents.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Переменная
              <select
                value={code}
                onChange={(event) => {
                  const v = k.variables.find(
                    (v) => v.code === event.target.value,
                  )!;
                  setCode(v.code);
                  setValue(
                    v.type === "boolean" ? true : v.type === "number" ? 0 : "",
                  );
                }}
              >
                {k.variables.map((v) => (
                  <option key={v.code} value={v.code}>
                    {v.name}
                  </option>
                ))}
              </select>
            </label>
            <ValueInput
              variable={k.variables.find((v) => v.code === code)}
              value={value}
              onChange={setValue}
            />
            <label>
              Объект / контекст
              <input
                value={context}
                onChange={(event) => setContext(event.target.value)}
              />
            </label>
            <label>
              Время наблюдения
              <input
                type="datetime-local"
                value={observed}
                onChange={(event) => setObserved(event.target.value)}
              />
            </label>
          </>
        )}
        <label>
          Автор
          <input
            value={author}
            onChange={(event) => setAuthor(event.target.value)}
          />
        </label>
        <ErrorMessage message={error} />
        <button className="primary" disabled={busy || value === undefined}>
          Сохранить
        </button>
      </form>
    </Modal>
  );
}
