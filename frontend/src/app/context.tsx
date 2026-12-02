import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import type { ReactNode } from "react";
import type { Domain, Knowledge } from "../entities/knowledge/types";
import { api } from "../shared/api";

type Identity = { name: string; role: "admin" | "user" };
type AppState = {
  identity: Identity | null;
  login: (value: Identity) => void;
  logout: () => void;
  domains: Domain[];
  domainId: number | null;
  setDomainId: (id: number | null) => void;
  knowledge: Knowledge | null;
  loading: boolean;
  error: string;
  refresh: () => Promise<void>;
  modelMode: "mock" | "local";
  setModelMode: (value: "mock" | "local") => void;
};
const Context = createContext<AppState | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [identity, setIdentity] = useState<Identity | null>(() => {
    try {
      return JSON.parse(sessionStorage.getItem("identity") ?? "null");
    } catch {
      return null;
    }
  });
  const [domains, setDomains] = useState<Domain[]>([]);
  const [domainId, setDomainId] = useState<number | null>(null);
  const [knowledge, setKnowledge] = useState<Knowledge | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [modelMode, setModelMode] = useState<"mock" | "local">("mock");
  const generation = useRef(0);
  const refresh = useCallback(async () => {
    const current = ++generation.current;
    setLoading(true);
    setError("");
    try {
      const list = await api<Domain[]>("/domains");
      if (current !== generation.current) return;
      setDomains(list);
      if (domainId === null) {
        setKnowledge(null);
      } else {
        const data = await api<Knowledge>(`/domains/${domainId}/knowledge`);
        if (current === generation.current) setKnowledge(data);
      }
    } catch (error) {
      if (current === generation.current) {
        setError(String(error instanceof Error ? error.message : error));
        setKnowledge(null);
      }
    } finally {
      if (current === generation.current) setLoading(false);
    }
  }, [domainId]);
  useEffect(() => {
    setKnowledge(null);
    void refresh();
    return () => {
      generation.current++;
    };
  }, [refresh]);
  function login(value: Identity) {
    sessionStorage.setItem("identity", JSON.stringify(value));
    setIdentity(value);
  }
  function logout() {
    sessionStorage.removeItem("identity");
    setIdentity(null);
  }
  return (
    <Context.Provider
      value={{
        identity,
        login,
        logout,
        domains,
        domainId,
        setDomainId,
        knowledge,
        loading,
        error,
        refresh,
        modelMode,
        setModelMode,
      }}
    >
      {children}
    </Context.Provider>
  );
}

export function useApp() {
  const state = useContext(Context);
  if (!state) throw new Error("AppProvider отсутствует");
  return state;
}
