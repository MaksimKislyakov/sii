import { useEffect, useState } from "react";
import { Download, FileText, Check, Sparkles } from "lucide-react";
import { useApp } from "../app/context";
import { api, post } from "../shared/api";
import { Busy, EmptyState, ErrorMessage, ValueInput } from "../shared/ui";
import type {
  Domain,
  Example,
  ExtractionReport,
  ExtractionResponse,
  ModelAnswer,
  Variable,
} from "../entities/knowledge/types";
import { AssignmentEditor } from "../features/knowledge/RuleEditor";

export function ImportPage() {
  const { domainId, setDomainId, domains, knowledge, modelMode, refresh } =
    useApp();
  const [examples, setExamples] = useState<Example[]>([]);
  const [exampleId, setExampleId] = useState("");
  const [text, setText] = useState("");
  const [filename, setFilename] = useState("");
  const [fileDate, setFileDate] = useState<string | null>(null);
  const [answer, setAnswer] = useState<ModelAnswer | null>(null);
  const [processing, setProcessing] = useState<ExtractionReport | null>(null);
  const [providedAnswer, setProvidedAnswer] = useState<ModelAnswer | null>(
    null,
  );
  const [agentId, setAgentId] = useState("");
  const [agentName, setAgentName] = useState("");
  const [domainName, setDomainName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  useEffect(() => {
    api<Example[]>("/examples")
      .then(setExamples)
      .catch((error) => setError(error.message));
  }, []);
  useEffect(() => {
    setAgentId("");
  }, [domainId]);
  async function loadExample(key: string) {
    setError("");
    setSuccess("");
    setAnswer(null);
    setProvidedAnswer(null);
    setBusy(true);
    try {
      const example = await api<Example>(`/examples/${key}`);
      setExampleId(key);
      setText(example.text!);
      setFilename(example.file_name!);
      setFileDate(null);
      setAgentName(example.agent_name);
      setDomainName(example.answer?.metadata?.domain_name ?? "");
      const matchingDomain = domains.find(
        (domain) => domain.name === example.answer?.metadata?.domain_name,
      );
      setDomainId(matchingDomain?.id ?? null);
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function loadFile(file: File | undefined) {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".txt")) {
      setError("Выберите файл .txt в кодировке UTF-8");
      return;
    }
    if (file.size > 2_000_000) {
      setError("Размер файла не должен превышать 2 МБ");
      return;
    }
    try {
      const content = await file.text();
      if (!content.trim()) throw new Error("Файл инструкции пуст");
      setText(content);
      setFilename(file.name);
      setFileDate(new Date(file.lastModified).toISOString());
      setExampleId("");
      setAnswer(null);
      setProvidedAnswer(null);
      setError("");
      setSuccess("");
    } catch (error) {
      setError((error as Error).message);
    }
  }
  async function extract() {
    setBusy(true);
    setError("");
    setSuccess("");
    setAnswer(null);
    setProcessing(null);
    try {
      const response = providedAnswer
        ? await post<ExtractionResponse>("/validate", {
            text,
            answer: providedAnswer,
          })
        : await post<ExtractionResponse>("/extract", {
            text,
            example_id: exampleId || null,
            mode: modelMode,
          });
      const result = response.answer;
      if (
        !Array.isArray(result.variables) ||
        !Array.isArray(result.facts) ||
        !Array.isArray(result.rules)
      )
        throw new Error("В ответе нужны массивы variables, facts и rules");
      setAnswer(result);
      setProcessing(response.processing ?? null);
      if (!domainName)
        setDomainName(
          result.metadata?.domain_name ?? filename.replace(/\.txt$/i, ""),
        );
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function save() {
    if (!answer) return;
    setBusy(true);
    setError("");
    try {
      let id = domainId;
      if (!id) {
        const domain = await post<Domain>("/domains", {
          name: domainName,
          description: null,
        });
        id = domain.id;
        setDomainId(id);
      }
      let selectedAgent = agentId ? Number(agentId) : null;
      if (!selectedAgent) {
        const agent = await post<{ id: number }>("/agents", {
          domain_id: id,
          name: agentName || filename.replace(/\.txt$/i, ""),
          description: null,
        });
        selectedAgent = agent.id;
      }
      const result = await post<{ facts_saved: number; rules_saved: number }>(
        "/imports",
        {
          text,
          file_name: filename,
          file_date: fileDate,
          domain_id: id,
          agent_id: selectedAgent,
          answer,
        },
      );
      setSuccess(
        `Сохранено: ${answer.variables.length} переменных, ${result.facts_saved} фактов и ${result.rules_saved} правил.`,
      );
      setAnswer(null);
      await refresh();
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const variables: Variable[] =
    answer?.variables.map((v, index) => ({
      id: index,
      code: v.id,
      name: v.name,
      type: v.type as Variable["type"],
      source_id: null,
      author: null,
    })) ?? [];
  return (
    <section className="page">
      <h1>Загрузка и разбор</h1>
      <div className="toolbar">
        <label className="file-button">
          <Download size={17} />
          {filename ? "Изменить файл .txt" : "Добавить файл .txt"}
          <input
            type="file"
            accept=".txt,text/plain"
            onChange={(event) => void loadFile(event.target.files?.[0])}
          />
        </label>
        <select
          aria-label="Учебный пример"
          value={exampleId}
          onChange={(event) => {
            if (event.target.value) void loadExample(event.target.value);
          }}
          disabled={busy}
        >
          <option value="">Открыть учебный пример</option>
          {examples.map((e) => (
            <option key={e.id} value={e.id}>
              {e.name}
            </option>
          ))}
        </select>
        {filename && (
          <span className="file-status">
            <Check size={16} />
            {filename}
          </span>
        )}
      </div>
      <ErrorMessage message={error} />
      {success && (
        <div className="success-message" role="status">
          <Check size={18} />
          {success}
        </div>
      )}
      {!text ? (
        <EmptyState>
          <FileText size={32} />
          <p>Добавьте файл в формате .txt.</p>
          <p>
            После загрузки можно извлечь переменные, факты и правила с помощью
            ИИ.
          </p>
          <small>Без запущенной модели выберите учебный пример.</small>
        </EmptyState>
      ) : (
        <>
          <div className="import-grid">
            <div>
              <label className="field-label">Исходный текст</label>
              <textarea
                className="instruction-text"
                value={text}
                onChange={(event) => {
                  setText(event.target.value);
                  setAnswer(null);
                  setProvidedAnswer(null);
                }}
              />
              <div className="actions">
                <button
                  className="primary"
                  disabled={busy || !text.trim()}
                  onClick={() => void extract()}
                >
                  {busy ? (
                    <Busy label="Разбор и проверка ответа…" />
                  ) : (
                    <>
                      <Sparkles size={16} />
                      Разобрать с помощью ИИ
                    </>
                  )}
                </button>
                <label className="text-button">
                  Загрузить готовый ответ JSON
                  <input
                    className="hidden-input"
                    type="file"
                    accept=".json,application/json"
                    onChange={async (event) => {
                      const file = event.target.files?.[0];
                      if (!file) return;
                      try {
                        const result = JSON.parse(
                          await file.text(),
                        ) as ModelAnswer;
                        if (
                          !Array.isArray(result.variables) ||
                          !Array.isArray(result.rules) ||
                          !Array.isArray(result.facts)
                        )
                          throw new Error("Ожидаются variables, facts и rules");
                        setProvidedAnswer(result);
                        setAnswer(null);
                        setError("");
                      } catch (error) {
                        setError((error as Error).message);
                      }
                    }}
                  />
                </label>
              </div>
              {providedAnswer && (
                <small className="muted">
                  Готовый ответ загружен. Нажмите «Разобрать», чтобы проверить
                  его перед сохранением.
                </small>
              )}
            </div>
            <aside className="import-settings">
              <h2>Куда сохранить знания</h2>
              {answer && (
                <>
                  <label>
                    Автор / источник знаний
                    <input
                      value={answer.metadata?.author ?? ""}
                      onChange={(event) =>
                        setAnswer({
                          ...answer,
                          metadata: {
                            ...answer.metadata,
                            author: event.target.value || null,
                          },
                        })
                      }
                    />
                  </label>
                  <label>
                    Дата документа
                    <input
                      type="date"
                      value={answer.metadata?.document_date ?? ""}
                      onChange={(event) =>
                        setAnswer({
                          ...answer,
                          metadata: {
                            ...answer.metadata,
                            document_date: event.target.value || null,
                          },
                        })
                      }
                    />
                  </label>
                </>
              )}

              {!domainId && (
                <label>
                  Создать область при сохранении
                  <input
                    required
                    value={domainName}
                    onChange={(event) => setDomainName(event.target.value)}
                    placeholder="Название предметной области"
                  />
                </label>
              )}
              {domainId && <p className="muted">{knowledge?.domain.name}</p>}
              <label>
                Специалист
                <select
                  value={agentId}
                  onChange={(event) => setAgentId(event.target.value)}
                >
                  <option value="">Создать нового</option>
                  {knowledge?.agents.map((agent) => (
                    <option key={agent.id} value={agent.id}>
                      {agent.name}
                    </option>
                  ))}
                </select>
              </label>
              {!agentId && (
                <label>
                  Имя нового специалиста
                  <input
                    value={agentName}
                    onChange={(event) => setAgentName(event.target.value)}
                    placeholder="Название набора знаний"
                  />
                </label>
              )}
              <p className="muted">
                {modelMode === "mock"
                  ? "Учебный режим использует подготовленный ответ только для выбранного примера."
                  : "Текст будет отправлен локальной модели в LM Studio."}
              </p>
            </aside>
          </div>
          {answer && (
            <section className="preview-section">
              {processing && processing.attempts > 1 && (
                <p className="muted">
                  Ответ прошёл дополнительный запрос к модели для исправления
                  ошибок.
                </p>
              )}
              {!!processing?.corrections.length && (
                <details>
                  <summary>
                    Исправлены обозначения переменных:{" "}
                    {processing.corrections.length}
                  </summary>
                  <ul>
                    {processing.corrections.map((item) => (
                      <li key={item.path}>
                        <code>{item.from}</code> → <code>{item.to}</code>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
              <div className="page-heading">
                <h2>Проверьте извлечённые знания</h2>
                <span className="tag">
                  {answer.variables.length} переменных · {answer.facts.length}{" "}
                  фактов · {answer.rules.length} правил
                </span>
              </div>
              <div className="variable-chips">
                {answer.variables.map((v, i) => (
                  <label key={v.id}>
                    <input
                      aria-label={`Название ${v.id}`}
                      value={v.name}
                      onChange={(event) =>
                        setAnswer({
                          ...answer,
                          variables: answer.variables.map((item, index) =>
                            index === i
                              ? { ...item, name: event.target.value }
                              : item,
                          ),
                        })
                      }
                    />
                    <small>{v.id}</small>
                  </label>
                ))}
              </div>
              {answer.facts.length > 0 && (
                <details>
                  <summary>Факты ({answer.facts.length})</summary>
                  <div className="form-stack">
                    {answer.facts.map((fact, i) => (
                      <div className="fact-preview" key={i}>
                        <span>
                          {variables.find((v) => v.code === fact.variable)
                            ?.name ?? fact.variable}
                        </span>
                        <ValueInput
                          variable={variables.find(
                            (v) => v.code === fact.variable,
                          )}
                          value={fact.value}
                          onChange={(value) => {
                            if (value !== undefined)
                              setAnswer({
                                ...answer,
                                facts: answer.facts.map((f, index) =>
                                  index === i ? { ...f, value } : f,
                                ),
                              });
                          }}
                        />
                      </div>
                    ))}
                  </div>
                </details>
              )}
              <div className="preview-rules">
                {answer.rules.map((rule, i) => (
                  <article className="rule-card" key={i}>
                    <header>
                      Правило {i + 1}
                      <button
                        className="text-button danger-text"
                        onClick={() =>
                          setAnswer({
                            ...answer,
                            rules: answer.rules.filter(
                              (_, index) => index !== i,
                            ),
                          })
                        }
                      >
                        Исключить
                      </button>
                    </header>
                    <div className="rule-body">
                      <label>
                        ЕСЛИ
                        <select
                          value={rule.conditions.operator}
                          onChange={(event) =>
                            setAnswer({
                              ...answer,
                              rules: answer.rules.map((r, index) =>
                                index === i
                                  ? {
                                      ...r,
                                      conditions: {
                                        ...r.conditions,
                                        operator: event.target.value as
                                          "and" | "or",
                                      },
                                    }
                                  : r,
                              ),
                            })
                          }
                        >
                          <option value="and">Все условия</option>
                          <option value="or">Хотя бы одно</option>
                        </select>
                      </label>
                      <AssignmentEditor
                        items={rule.conditions.items}
                        variables={variables}
                        onChange={(items) =>
                          setAnswer({
                            ...answer,
                            rules: answer.rules.map((r, index) =>
                              index === i
                                ? {
                                    ...r,
                                    conditions: { ...r.conditions, items },
                                  }
                                : r,
                            ),
                          })
                        }
                      />
                      <label>ТО</label>
                      <AssignmentEditor
                        items={rule.conclusions}
                        variables={variables}
                        onChange={(items) =>
                          setAnswer({
                            ...answer,
                            rules: answer.rules.map((r, index) =>
                              index === i ? { ...r, conclusions: items } : r,
                            ),
                          })
                        }
                      />
                    </div>
                    <blockquote>{rule.quote}</blockquote>
                  </article>
                ))}
              </div>
              {!!answer.unprocessed_fragments?.length && (
                <div className="warning-message">
                  Требуют ручного разбора:
                  {answer.unprocessed_fragments.map((item, index) => (
                    <p key={index}>
                      {item.quote} — {item.reason}
                    </p>
                  ))}
                </div>
              )}
              <div className="actions">
                <button
                  className="primary"
                  disabled={
                    busy ||
                    (!domainId && !domainName.trim()) ||
                    answer.rules.some(
                      (rule) =>
                        !rule.conditions.items.length ||
                        !rule.conclusions.length,
                    )
                  }
                  onClick={() => void save()}
                >
                  {busy ? "Сохранение…" : "Сохранить в БД"}
                </button>
                <small>
                  Противоречащие записи сохраняются для последующей проверки.
                </small>
              </div>
            </section>
          )}
        </>
      )}
    </section>
  );
}
