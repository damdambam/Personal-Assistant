// main tsx file

import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import { api } from "@/api";
import { Chat } from "./Chat";
import { LoginForm } from "@/components/login-form";

function App() {
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    let cancelled = false;
    api<{ email: string }>("/me")
      .then((user) => {
        if (!cancelled) setUserEmail(user.email);
      })
      .catch(() => {
        if (!cancelled) setUserEmail(null);
      })
      .finally(() => {
        if (!cancelled) setChecking(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleLogout() {
    try {
      await api("/logout", {});
    } finally {
      setUserEmail(null);
    }
  }

  if (checking) {
    return (
      <div className="flex min-h-svh items-center justify-center bg-muted text-sm text-muted-foreground">
        로그인 상태 확인 중...
      </div>
    );
  }

  if (userEmail) {
    return (
      <Chat
        userEmail={userEmail}
        onLogout={handleLogout}
        onUnauthorized={() => setUserEmail(null)}
      />
    );
  }

  return (
    <div className="flex min-h-svh flex-col items-center justify-center bg-muted p-6 md:p-10">
      <div className="w-full max-w-sm md:max-w-4xl">
        <LoginForm onLogin={setUserEmail} />
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
