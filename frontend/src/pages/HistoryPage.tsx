import { useEffect, useState } from "react";
import { Search, ChevronRight } from "lucide-react";
import { useApp } from "../app/context";
import type { HistoryItem } from "../entities/knowledge/types";
import { api } from "../shared/api";
import { EmptyState, ErrorMessage, Modal } from "../shared/ui";
import { RunExplanation } from "../features/inference/RunExplanation";

export function HistoryPage() {
  const { identity, domainId, domains } = useApp();
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [search, setSearch] = useState("");
  const [period, setPeriod] = useState("all");
  const [selected, setSelected] = useState<HistoryItem | null>(null);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  useEffect(() => {
    let cancelled = false;
    api<HistoryItem[]>(
      `/history?user_name=${encodeURIComponent(identity!.name)}${domainId ? `&domain_id=${domainId}` : ""}`,
    )
      .then((items) => {
        if (!cancelled) setItems(items);
      })
      .catch((error) => {
        if (!cancelled) setError(error.message);
      });
    return () => {
      cancelled = true;
    };
  }, [identity, domainId]);
  useEffect(() => {
    setPage(1);
  }, [search, period, domainId]);
  const filtered = items.filter((item) => {
    const text = `${item.question ?? ""} ${domains.find((d) => d.id === item.domain_id)?.name ?? ""}`;
    if (!text.toLocaleLowerCase().includes(search.toLocaleLowerCase()))
      return false;
    const age = Date.now() - new Date(item.created_at).getTime();
    return period === "all" || age <= Number(period) * 86400000;
  });
  return (
    <section className="page">
      <h1>История</h1>
      <div className="toolbar">
        <label className="search-field">
          <Search size={18} />
          <input
            aria-label="Поиск по истории"
            placeholder="Поиск"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <select
          aria-label="Период"
          value={period}
          onChange={(event) => setPeriod(event.target.value)}
        >
          <option value="all">По дате</option>
          <option value="1">За сутки</option>
          <option value="7">За неделю</option>
          <option value="30">За месяц</option>
        </select>
      </div>
      <ErrorMessage message={error} />
      <div className="history-list">
        {filtered.slice((page - 1) * 5, page * 5).map((item) => (
          <button
            className="history-row"
            key={item.id}
            onClick={() => setSelected(item)}
          >
            <time>
              {new Date(item.created_at).toLocaleString("ru", {
                day: "numeric",
                month: "long",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </time>
            <div>
              <h2>
                {domains.find((d) => d.id === item.domain_id)?.name ??
                  "Предметная область"}
              </h2>
              <p>
                {item.question ??
                  (item.mode === "forward" ? "Прямой вывод" : "Обратный вывод")}
              </p>
            </div>
            <span className="history-outcome">
              Применено правил: {item.result.steps.length}
              {item.result.conflicts.length > 0 && (
                <small>Нужно уточнение</small>
              )}
            </span>
            <ChevronRight size={20} />
          </button>
        ))}
      </div>
      {!filtered.length && (
        <EmptyState>
          Сохранённых запусков пока нет. Начните диалог или запустите вывод.
        </EmptyState>
      )}
      {filtered.length > 0 && (
        <footer className="pagination">
          <span>
            {(page - 1) * 5 + 1}–{Math.min(page * 5, filtered.length)} из{" "}
            {filtered.length}
          </span>
          <button
            className="outline"
            disabled={page === 1}
            onClick={() => setPage(page - 1)}
          >
            Назад
          </button>
          <span>{page}</span>
          <button
            className="outline"
            disabled={page * 5 >= filtered.length}
            onClick={() => setPage(page + 1)}
          >
            Вперёд
          </button>
        </footer>
      )}
      {selected && (
        <Modal
          title="Объяснение сохранённого результата"
          onClose={() => setSelected(null)}
        >
          <RunExplanation result={selected.result} />
        </Modal>
      )}
    </section>
  );
}
