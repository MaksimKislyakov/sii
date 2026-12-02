import { X, CircleAlert, LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";
import type { Value, Variable } from "../entities/knowledge/types";

export function EmptyState({ children }: { children: ReactNode }) {
  return <div className="empty-state">{children}</div>;
}

export function ErrorMessage({ message }: { message: string }) {
  return message ? (
    <div className="error-message" role="alert">
      <CircleAlert size={18} />
      {message}
    </div>
  ) : null;
}

export function Busy({ label = "Подождите…" }: { label?: string }) {
  return (
    <span className="busy">
      <LoaderCircle size={16} className="spin" />
      {label}
    </span>
  );
}

export function Modal({
  title,
  children,
  onClose,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
}) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <section
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <header>
          <h2>{title}</h2>
          <button
            className="icon-button"
            onClick={onClose}
            aria-label="Закрыть"
          >
            <X size={20} />
          </button>
        </header>
        {children}
      </section>
    </div>
  );
}

export function ValueInput({
  variable,
  value,
  onChange,
  unknown = false,
}: {
  variable: Variable | undefined;
  value: Value | undefined;
  onChange: (value: Value | undefined) => void;
  unknown?: boolean;
}) {
  if (!variable) return null;
  if (variable.type === "boolean")
    return (
      <select
        aria-label="Значение"
        value={value === undefined ? "" : String(value)}
        onChange={(event) =>
          onChange(
            event.target.value === ""
              ? undefined
              : event.target.value === "true",
          )
        }
      >
        {unknown && <option value="">Неизвестно</option>}
        <option value="true">Да</option>
        <option value="false">Нет</option>
      </select>
    );
  return (
    <input
      aria-label="Значение"
      type={variable.type === "number" ? "number" : "text"}
      value={value === undefined ? "" : String(value)}
      onChange={(event) =>
        onChange(
          variable.type === "number"
            ? event.target.value === ""
              ? undefined
              : Number(event.target.value)
            : event.target.value,
        )
      }
    />
  );
}
