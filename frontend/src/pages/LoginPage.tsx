import { useState } from "react";
import { useApp } from "../app/context";

export function LoginPage() {
  const { login } = useApp();
  const [name, setName] = useState("");
  const [role, setRole] = useState<"admin" | "user">("admin");
  return (
    <main className="login-page">
      <form
        className="login-card"
        onSubmit={(event) => {
          event.preventDefault();
          if (name.trim()) login({ name: name.trim(), role });
        }}
      >
        <h1>Вход</h1>
        <input
          aria-label="Имя"
          placeholder="Ввод имени"
          value={name}
          onChange={(event) => setName(event.target.value)}
          maxLength={200}
          required
        />
        <div className="role-switch">
          <button
            type="button"
            className={role === "admin" ? "selected" : ""}
            onClick={() => setRole("admin")}
          >
            Администратор
          </button>
          <button
            type="button"
            className={role === "user" ? "selected" : ""}
            onClick={() => setRole("user")}
          >
            Пользователь
          </button>
        </div>
        <button className="outline login-button" disabled={!name.trim()}>
          Войти
        </button>
        <small>Учебный режим · выбор роли без пароля</small>
      </form>
    </main>
  );
}
