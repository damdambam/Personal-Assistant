import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { api, ApiError } from "./api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

type Message = { role: string; text: string };

type ChatResponse = { answer: string };

type ChatProps = {
  userEmail?: string;
  onLogout?: () => void;
  onUnauthorized?: () => void;
};

export function Chat({ userEmail, onLogout, onUnauthorized }: ChatProps = {}) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [sending, setSending] = useState(false);

  const conversation = useRef<HTMLElement>(null);

  useEffect(() => {
    const panel = conversation.current;
    if (panel) panel.scrollTop = panel.scrollHeight;
  }, [messages, sending]);

  async function sendQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = question.trim();
    if (!text || sending) return;

    setMessages((previous) => [...previous, { role: "나", text }]);
    setQuestion("");
    setSending(true);

    try {
      const { answer } = await api<ChatResponse>("/chat", { question: text });
      setMessages((previous) => [
        ...previous,
        { role: "Personal Assistant", text: answer },
      ]);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized?.();
        return;
      }
      setMessages((previous) => [
        ...previous,
        {
          role: "오류",
          text: err instanceof Error ? err.message : "백엔드에 연결할 수 없습니다.",
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  return (
    <main className="mx-auto flex h-dvh max-w-[760px] flex-col px-3 py-2">
      <header className="flex flex-wrap items-center justify-between gap-2 border-b pb-3 pt-2">
        <h1 className="text-xl font-bold">Personal Assistant</h1>
        {(userEmail || onLogout) && (
          <div className="flex items-center gap-3 text-sm text-muted-foreground">
            {userEmail && <span>{userEmail}</span>}
            {onLogout && (
              <Button variant="outline" size="sm" onClick={onLogout}>
                로그아웃
              </Button>
            )}
          </div>
        )}
      </header>
      <section
        ref={conversation}
        role="log"
        aria-label="대화 기록"
        className="min-h-0 flex-1 overflow-y-auto py-3 [overflow-wrap:anywhere]"
      >
        {messages.map((message, index) => (
          <article
            key={index}
            aria-label={message.role === "나" ? "내 질문" : message.role}
            style={{
              marginBlock: message.role === "나" ? "24px 12px" : "0 24px",
              whiteSpace: "pre-wrap",
              lineHeight: 1.6,
              ...(message.role === "나" && {
                width: "fit-content",
                maxWidth: "80%",
                marginLeft: "auto",
                background: "#edf2f7",
                borderRadius: 12,
                padding: "8px 12px",
              }),
            }}
          >
            {message.role !== "나" && <strong>{message.role}</strong>}
            <div>{message.text}</div>
          </article>
        ))}
        {sending && (
          <p className="text-sm text-muted-foreground">
            Personal Assistant가 답변을 준비하고 있습니다.
          </p>
        )}
      </section>
      <form
        onSubmit={sendQuestion}
        className="flex items-center gap-2 border-t py-3"
      >
        <label htmlFor="question" className="shrink-0 text-sm font-medium">
          질문
        </label>
        <Input
          id="question"
          placeholder="질문을 입력하세요"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          required
          className="min-w-0 flex-1"
        />
        <Button disabled={sending} type="submit">
          {sending ? "응답 대기 중" : "보내기"}
        </Button>
      </form>
    </main>
  );
}
