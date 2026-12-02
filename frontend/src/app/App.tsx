import { HashRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppProvider, useApp } from "./context";
import { Layout } from "./Layout";
import { LoginPage } from "../pages/LoginPage";
import { ImportPage } from "../pages/ImportPage";
import { KnowledgePage } from "../pages/KnowledgePage";
import { ConflictsPage } from "../pages/ConflictsPage";
import { ConsolePage } from "../pages/ConsolePage";
import { ChatPage } from "../pages/ChatPage";
import { HistoryPage } from "../pages/HistoryPage";

function ApplicationRoutes() {
  const { identity } = useApp();
  if (!identity) return <LoginPage />;
  const admin = identity.role === "admin";
  return (
    <Routes>
      <Route element={<Layout />}>
        {admin ? (
          <>
            <Route path="upload" element={<ImportPage />} />
            <Route path="knowledge" element={<KnowledgePage />} />
            <Route path="conflicts" element={<ConflictsPage />} />
            <Route path="console" element={<ConsolePage />} />
          </>
        ) : (
          <>
            <Route path="chat" element={<ChatPage />} />
            <Route path="history" element={<HistoryPage />} />
          </>
        )}
        <Route
          path="*"
          element={<Navigate to={admin ? "/upload" : "/chat"} replace />}
        />
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <HashRouter>
      <AppProvider>
        <ApplicationRoutes />
      </AppProvider>
    </HashRouter>
  );
}
