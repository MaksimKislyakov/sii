import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Download,
  Files,
  CircleAlert,
  Settings,
  ChevronRight,
  LogOut,
  UserRound,
  MessageCircle,
  History,
  Plus,
  Menu,
  X,
} from "lucide-react";
import { useApp } from "./context";
import { Modal, ErrorMessage } from "../shared/ui";
import { post } from "../shared/api";
import type { Domain } from "../entities/knowledge/types";

export function Layout() {
  const {
    identity,
    logout,
    domains,
    domainId,
    setDomainId,
    knowledge,
    error,
    refresh,
    modelMode,
    setModelMode,
  } = useApp();
  const [create, setCreate] = useState<"domain" | "agent" | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  const [menu, setMenu] = useState(false);
  const navigate = useNavigate();
  const admin = identity?.role === "admin";
  const links = admin
    ? [
        { path: "/upload", name: "Загрузка и разбор", icon: Download },
        { path: "/knowledge", name: "База знаний", icon: Files },
        { path: "/conflicts", name: "Конфликты правил", icon: CircleAlert },
        { path: "/console", name: "Тестовая консоль", icon: Settings },
      ]
    : [
        { path: "/chat", name: "Чат", icon: MessageCircle },
        { path: "/history", name: "История", icon: History },
      ];
  async function save() {
    setBusy(true);
    setFormError("");
    try {
      if (create === "domain") {
        const row = await post<Domain>("/domains", {
          name,
          description: description || null,
        });
        setDomainId(row.id);
      } else
        await post("/agents", {
          domain_id: domainId,
          name,
          description: description || null,
        });
      await refresh();
      setCreate(null);
      setName("");
      setDescription("");
    } catch (error) {
      setFormError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="application">
      <button
        className="mobile-toggle icon-button"
        aria-label="Открыть меню"
        onClick={() => setMenu(!menu)}
      >
        {menu ? <X /> : <Menu />}
      </button>
      <aside className={`sidebar ${menu ? "open" : ""}`}>
        <nav>
          {links.map((link) => (
            <NavLink
              key={link.path}
              to={link.path}
              onClick={() => setMenu(false)}
              className={({ isActive }) =>
                isActive ? "nav-item active" : "nav-item"
              }
            >
              <link.icon size={22} />
              <span>{link.name}</span>
              <ChevronRight size={20} />
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <span className="live-dot" />
          Песочница экспертных систем<small>Учебный проект · А14</small>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="scope-controls">
            <select
              aria-label="Предметная область"
              value={domainId ?? ""}
              onChange={(event) =>
                setDomainId(
                  event.target.value ? Number(event.target.value) : null,
                )
              }
            >
              <option value="">Выбор области</option>
              {domains.map((domain) => (
                <option key={domain.id} value={domain.id}>
                  {domain.name}
                </option>
              ))}
            </select>
            {admin && (
              <button
                className="icon-button"
                title="Добавить область"
                aria-label="Добавить область"
                onClick={() => {
                  setName("");
                  setDescription("");
                  setCreate("domain");
                }}
              >
                <Plus size={19} />
              </button>
            )}
          </div>
          <div className="identity">
            <span className="avatar">
              <UserRound size={17} />
            </span>
            <span title={identity?.name}>{identity?.name}</span>
            <button
              className="icon-button"
              title="Выйти"
              aria-label="Выйти"
              onClick={() => {
                logout();
                navigate("/");
              }}
            >
              <LogOut size={25} />
            </button>
          </div>
        </header>
        <div className="workspace-controls">
          <span className="muted">
            {knowledge?.agents.length ?? 0} специалистов
          </span>
          {admin && domainId && (
            <button
              className="text-button"
              onClick={() => {
                setName("");
                setDescription("");
                setCreate("agent");
              }}
            >
              <Plus size={14} />
              Добавить специалиста
            </button>
          )}
          <label className="mode-select">
            Обработка текста{" "}
            <select
              value={modelMode}
              onChange={(event) =>
                setModelMode(event.target.value as "mock" | "local")
              }
            >
              <option value="mock">Учебные примеры</option>
              <option value="local">Локальная модель</option>
            </select>
          </label>
        </div>
        <ErrorMessage message={error} />
        <Outlet />
      </div>
      {create && (
        <Modal
          title={
            create === "domain"
              ? "Новая предметная область"
              : "Новый специалист"
          }
          onClose={() => setCreate(null)}
        >
          <form
            className="form-stack"
            onSubmit={(event) => {
              event.preventDefault();
              void save();
            }}
          >
            <label>
              Название
              <input
                autoFocus
                required
                value={name}
                onChange={(event) => setName(event.target.value)}
                maxLength={200}
              />
            </label>
            <label>
              Описание
              <textarea
                value={description}
                onChange={(event) => setDescription(event.target.value)}
              />
            </label>
            <ErrorMessage message={formError} />
            <button className="primary" disabled={busy || !name.trim()}>
              {busy ? "Сохранение…" : "Создать"}
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
}
