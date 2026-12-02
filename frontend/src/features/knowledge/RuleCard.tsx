import type { Knowledge, Rule } from "../../entities/knowledge/types";
import { assignmentText } from "../../entities/knowledge/format";

export function RuleCard({
  rule,
  knowledge,
  onEdit,
}: {
  rule: Rule;
  knowledge: Knowledge;
  onEdit?: () => void;
}) {
  return (
    <article className="rule-card">
      <header>
        <span>
          {knowledge.agents.find((agent) => agent.id === rule.agent_id)?.name ??
            "Специалист"}
        </span>
        <span className="muted">
          №{rule.id} · приоритет {rule.priority}
        </span>
      </header>
      <div className="rule-body">
        {rule.conditions.items.map((item, index) => (
          <p key={index}>
            <b>
              {index === 0
                ? "ЕСЛИ"
                : rule.conditions.operator === "and"
                  ? "И"
                  : "ИЛИ"}
            </b>
            <span>{assignmentText(item, knowledge.variables)}</span>
          </p>
        ))}
        {rule.conclusions.map((item, index) => (
          <p key={index}>
            <b>ТО</b>
            <span>{assignmentText(item, knowledge.variables)}</span>
          </p>
        ))}
      </div>
      <blockquote>{rule.quote}</blockquote>
      <footer>
        <small>
          {knowledge.sources.find((source) => source.id === rule.source_id)
            ?.file_name ?? "Ручной ввод"}
        </small>
        {onEdit && (
          <button className="text-button" onClick={onEdit}>
            Редактировать
          </button>
        )}
      </footer>
    </article>
  );
}
