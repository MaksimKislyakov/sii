import { useState } from "react";
import { X, Plus } from "lucide-react";
import type { Value, Variable } from "../../entities/knowledge/types";
import { assignmentText } from "../../entities/knowledge/format";
import { ValueInput } from "../../shared/ui";

export function WorkingMemory({
  variables,
  values,
  onChange,
}: {
  variables: Variable[];
  values: Record<string, Value>;
  onChange: (values: Record<string, Value>) => void;
}) {
  const [code, setCode] = useState("");
  const [value, setValue] = useState<Value | undefined>(true);
  return (
    <>
      <div className="form-stack">
        <select
          aria-label="Добавить факт"
          value={code}
          onChange={(event) => {
            setCode(event.target.value);
            const variable = variables.find(
              (v) => v.code === event.target.value,
            );
            setValue(
              variable?.type === "number"
                ? 0
                : variable?.type === "string"
                  ? ""
                  : true,
            );
          }}
        >
          <option value="">Выберите переменную…</option>
          {variables.map((v) => (
            <option key={v.code} value={v.code}>
              {v.name}
            </option>
          ))}
        </select>
        {code && (
          <ValueInput
            variable={variables.find((v) => v.code === code)}
            value={value}
            onChange={setValue}
          />
        )}
        <button
          className="outline"
          disabled={!code || value === undefined}
          onClick={() => {
            if (value !== undefined) {
              onChange({ ...values, [code]: value });
              setCode("");
            }
          }}
        >
          <Plus size={15} />
          Добавить
        </button>
      </div>
      <div className="memory-chips">
        {Object.entries(values).map(([variable, value]) => (
          <span key={variable}>
            {assignmentText({ variable, value }, variables)}
            <button
              aria-label={`Убрать ${variable}`}
              onClick={() => {
                const updated = { ...values };
                delete updated[variable];
                onChange(updated);
              }}
            >
              <X size={13} />
            </button>
          </span>
        ))}
      </div>
    </>
  );
}
