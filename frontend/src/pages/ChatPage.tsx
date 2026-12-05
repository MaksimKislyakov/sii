import { useEffect, useRef, useState } from "react";
import { ArrowUp, Bot, FileText } from "lucide-react";
import { useApp } from "../app/context";
import type { RunResult, Value } from "../entities/knowledge/types";
import { displayValue, variableName } from "../entities/knowledge/format";
import { post } from "../shared/api";
import { EmptyState, ErrorMessage } from "../shared/ui";
import { RunExplanation } from "../features/inference/RunExplanation";

type Message = { id: number; text: string; user: boolean; result?: RunResult };
export function ChatPage() {
  const { domainId, knowledge, identity, modelMode } = useApp();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [values, setValues] = useState<Record<string, Value>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [expanded, setExpanded] = useState<number | null>(null);
  const [pending, setPending] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    setMessages([]);
    setValues({});
    setPending(null);
    setError("");
  }, [domainId]);
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, pending]);
  if (!knowledge || !domainId)
    return (
      <section className="page">
        <h1>Чат</h1>
        <EmptyState>
          Выберите предметную область. Администратор может добавить инструкции и
          специалистов.
        </EmptyState>
      </section>
    );
  async function send(text: string, override?: Record<string, Value>) {
    if (!text.trim() || busy) return;
    setBusy(true);
    setError("");
    setInput("");
    setMessages((previous) => [
      ...previous,
      { id: Date.now(), text, user: true },
    ]);
    try {
      const body = {
        overrides: override ?? values,
        user_name: identity!.name,
        use_saved_facts: false,
      };
      const result = override
        ? await post<RunResult>(`/domains/${domainId}/inference`, {
            ...body,
            question: text,
          })
        : await post<RunResult>(`/domains/${domainId}/chat`, {
            ...body,
            message: text,
            model_mode: modelMode,
          });
      const inputs = {
        ...(override ?? values),
        ...Object.fromEntries(
          (result.extracted_facts ?? []).map((fact) => [
            fact.variable,
            fact.value,
          ]),
        ),
      };
      setValues(inputs);
      const derived = [
        ...new Set(
          result.steps.flatMap((step) =>
            step.conclusions.map((item) => item.variable),
          ),
        ),
      ];
      const conclusionsText = derived
        .map(
          (code) =>
            `${variableName(code, result.variables)}: ${displayValue(result.memory[code])}`,
        )
        .join("\n");
      const conflictText = result.conflicts
        .map((conflict) => {
          const rules = conflict.rule_ids?.length
            ? `Правила ${conflict.rule_ids.map((id) => `№${id}`).join(", ")}: `
            : "";
          return `${rules}${variableName(conflict.variable, result.variables)}. ${conflict.explanation}`;
        })
        .join("\n");
      const response = result.conflicts.length
        ? `Обнаружено противоречие, которое мешает получить однозначную рекомендацию.\n${conflictText}\nАдминистратору нужно проверить конфликтующие записи и приоритеты правил.${conclusionsText ? `\n\nНезависимые результаты:\n${conclusionsText}` : ""}`
        : conclusionsText ||
          (result.unrecognized?.length
            ? modelMode === "mock"
              ? "Не удалось уверенно выделить факты. В учебном режиме используйте подготовленные фразы или ответьте на вопрос ниже."
              : "Не удалось сопоставить описание с переменными выбранной базы знаний. Уточните симптомы или ответьте на вопрос ниже. Администратор может добавить недостающие знания."
            : "Пока недостаточно данных для рекомендации.");
      const messageId = Date.now() + 1;
      setMessages((previous) => [
        ...previous,
        { id: messageId, text: response, user: false, result },
      ]);
      if (result.conflicts.length) setExpanded(messageId);
      const missing = knowledge!.rules
        .flatMap((rule) => rule.conditions.items)
        .find(
          (item) =>
            result.memory[item.variable] === undefined &&
            knowledge!.variables.find((v) => v.code === item.variable)?.type ===
              "boolean",
        );
      setPending(result.conflicts.length ? null : (missing?.variable ?? null));
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const sample = knowledge.domain.name.includes("растен")
    ? "Почва сухая"
    : knowledge.domain.name.includes("Строит")
      ? "Поверхность сухая, поверхность очищена"
      : "Компьютер не реагирует на кнопку, индикаторы не горят, розетка исправна, кабель питания подключён";
  return (
    <section className="page chat-page">
      <div className="page-heading">
        <h1>Чат</h1>
        <button
          className="text-button"
          onClick={() => {
            setMessages([]);
            setValues({});
            setPending(null);
          }}
        >
          Новый диалог
        </button>
      </div>
      <div className="chat-scroll">
        <div className="chat-date">
          {new Intl.DateTimeFormat("ru", {
            day: "numeric",
            month: "long",
          }).format(new Date())}
        </div>
        {!messages.length && (
          <EmptyState>
            <Bot size={30} />
            <p>Опишите ситуацию своими словами.</p>
            <small>
              Рекомендации строятся по правилам выбранной базы знаний.
            </small>
            <button
              className="example-prompt"
              onClick={() => void send(sample)}
            >
              {sample}
            </button>
          </EmptyState>
        )}
        {messages.map((message) => (
          <div
            key={message.id}
            className={`chat-message ${message.user ? "from-user" : "from-system"}`}
          >
            <div className="bubble">
              {!message.user && (
                <h3>
                  <Bot size={17} />
                  Результат системы
                </h3>
              )}
              <p>{message.text}</p>
              {message.result && (
                <div className="chat-actions">
                  <button
                    className="text-button"
                    onClick={() =>
                      setExpanded(expanded === message.id ? null : message.id)
                    }
                  >
                    Почему такой ответ?
                  </button>
                  <button
                    className="text-button"
                    onClick={() => window.print()}
                  >
                    <FileText size={14} />
                    Печать / PDF
                  </button>
                </div>
              )}
            </div>
            {message.result && expanded === message.id && (
              <RunExplanation result={message.result} />
            )}
          </div>
        ))}
        {pending && (
          <div className="follow-up">
            <p>
              Уточните:{" "}
              {variableName(pending, knowledge.variables).toLocaleLowerCase()}?
            </p>
            <div className="actions">
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  void send(
                    `${variableName(pending, knowledge.variables)}: да`,
                    { ...values, [pending]: true },
                  )
                }
              >
                Да
              </button>
              <button
                className="outline"
                disabled={busy}
                onClick={() =>
                  void send(
                    `${variableName(pending, knowledge.variables)}: нет`,
                    { ...values, [pending]: false },
                  )
                }
              >
                Нет
              </button>
            </div>
          </div>
        )}
        {busy && <p className="muted">Обработка…</p>}
        <div ref={endRef} />
      </div>
      <ErrorMessage message={error} />
      <form
        className="chat-input"
        onSubmit={(event) => {
          event.preventDefault();
          void send(input);
        }}
      >
        <input
          aria-label="Сообщение"
          placeholder="Опишите проблему своими словами…"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          maxLength={10000}
        />
        <button
          className="send-button"
          aria-label="Отправить"
          disabled={busy || !input.trim()}
        >
          <ArrowUp size={21} />
        </button>
      </form>
      {modelMode === "mock" && (
        <small className="chat-mode-note">
          Учебный режим: распознаются подготовленные фразы примеров. Ответы «Да
          / Нет» работают для любых булевых переменных.
        </small>
      )}
    </section>
  );
}
