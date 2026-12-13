"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { API_URL } from "@/lib/env";
import type { AskDetail } from "./AskButton";

type Source = { title: string; url: string };
type Message = { role: "user" | "assistant"; content: string; sources?: Source[]; failed?: boolean };

const ERRORS: Record<string, string> = {
  rate_limited: "Too many questions in a short time. Wait a minute and try again.",
  quota: "The assistant has reached its limit for today.",
  busy: "The model service is busy. Try again in a minute.",
  unavailable: "The assistant is unavailable right now.",
};

const safeUrl = (url: string) =>
  (url.startsWith("/") && !url.startsWith("//")) || url.startsWith("https://github.com/rudra-swnt-12/");

async function readStream(res: Response, onEvent: (event: string, data: unknown) => void) {
  const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) return;
    buffer += value;
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      const event = /^event: (.*)$/m.exec(frame)?.[1];
      const data = /^data: (.*)$/m.exec(frame)?.[1];
      if (event && data) onEvent(event, JSON.parse(data));
    }
  }
}

export function Chat({ email }: { email: string }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const log = useRef<HTMLDivElement>(null);
  const abort = useRef<AbortController | null>(null);
  const [project, setProject] = useState<AskDetail>({});
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [waking, setWaking] = useState(false);
  const [announce, setAnnounce] = useState("");

  useEffect(() => {
    const open = (e: Event) => {
      setProject((e as CustomEvent<AskDetail>).detail ?? {});
      if (!dialog.current?.open) dialog.current?.showModal();
      // Wake a sleeping server before the first question is sent.
      fetch(`${API_URL}/api/health`).catch(() => {});
    };
    window.addEventListener("ask", open);
    return () => {
      window.removeEventListener("ask", open);
      abort.current?.abort();
    };
  }, []);

  useEffect(() => {
    log.current?.scrollTo({ top: log.current.scrollHeight });
  }, [messages, waking]);

  async function send(question: string) {
    const message = question.trim();
    if (!message || busy) return;
    const history = messages
      .filter((m) => !m.failed && m.content)
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content.slice(0, 1500) }));
    setMessages((all) => [...all, { role: "user", content: message }, { role: "assistant", content: "" }]);
    setDraft("");
    setBusy(true);
    setAnnounce("");

    const update = (patch: Partial<Message>) =>
      setMessages((all) => [...all.slice(0, -1), { ...all[all.length - 1], ...patch }]);
    const controller = new AbortController();
    abort.current = controller;
    const slow = setTimeout(() => setWaking(true), 4000);
    const limit = setTimeout(() => controller.abort(), 100_000);
    let answer = "";
    let finished = false;
    const fail = (code: string) => {
      const text = ERRORS[code] ?? ERRORS.unavailable;
      update({ content: answer ? `${answer}\n\n${text}` : text, failed: true });
      setAnnounce(text);
    };

    try {
      const res = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, history, project: project.slug ?? null }),
        signal: controller.signal,
      });
      clearTimeout(slow);
      setWaking(false);
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        fail(body.code);
        return;
      }
      await readStream(res, (event, data) => {
        if (event === "token") {
          answer += (data as { text: string }).text;
          update({ content: answer });
        } else if (event === "sources") {
          update({ sources: (data as Source[]).filter((s) => safeUrl(s.url)) });
        } else if (event === "done") {
          finished = true;
          setAnnounce(answer);
        } else if (event === "error") {
          finished = true;
          fail((data as { code: string }).code);
        }
      });
      if (!finished) fail("unavailable");
    } catch {
      fail("unavailable");
    } finally {
      clearTimeout(slow);
      clearTimeout(limit);
      setWaking(false);
      setBusy(false);
    }
  }

  if (!API_URL) return null;

  const suggestions = project.name
    ? [`What problem does ${project.name} solve?`, `How is ${project.name} built?`, `What are the limits of ${project.name}?`]
    : ["Which project shows the most systems work?", "What design experience does Rudra have?", "What did he do in e-Yantra?"];
  const last = messages[messages.length - 1];

  return (
    <dialog ref={dialog} className="chat" aria-labelledby="chat-title">
      <div className="chat-head">
        <div>
          <h2 id="chat-title">Ask about {project.name ?? "Rudra’s work"}</h2>
          <p>An AI assistant, not Rudra. It can make mistakes.</p>
        </div>
        <button type="button" className="btn btn-small" onClick={() => dialog.current?.close()}>Close</button>
      </div>

      <div className="chat-log" ref={log}>
        {messages.length === 0 && (
          <ul className="chat-suggest">
            {suggestions.map((s) => (
              <li key={s}><button type="button" onClick={() => send(s)}>{s}</button></li>
            ))}
          </ul>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg msg-${m.role}`}>
            <span className="sr-only">{m.role === "user" ? "You:" : "Assistant:"}</span>
            <p>{m.content ? m.content.replaceAll("**", "") : "Reading the project notes…"}</p>
            {m.sources && m.sources.length > 0 && (
              <p className="msg-sources">
                Sources:{" "}
                {m.sources.map((s) =>
                  s.url.startsWith("/") ? (
                    <Link key={s.url} href={s.url} onClick={() => dialog.current?.close()}>{s.title}</Link>
                  ) : (
                    <a key={s.url} href={s.url} target="_blank" rel="noreferrer">{s.title}</a>
                  ),
                )}
              </p>
            )}
          </div>
        ))}
        {waking && <p className="chat-note">The server is waking up. This can take about a minute.</p>}
        {last?.failed && (
          <p className="chat-note">
            You can <Link href="/#work" onClick={() => dialog.current?.close()}>read the project pages</Link>
            {email ? <> or <a href={`mailto:${email}`}>email Rudra</a></> : null} instead.
          </p>
        )}
      </div>

      <p className="sr-only" aria-live="polite">{announce}</p>

      <form className="chat-form" onSubmit={(e) => { e.preventDefault(); send(draft); }}>
        <label htmlFor="chat-input" className="sr-only">Your question</label>
        <input id="chat-input" value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={500}
          placeholder="Ask a question" autoComplete="off" />
        <button type="submit" className="btn btn-lime" disabled={busy || !draft.trim()}>Send</button>
      </form>
      <p className="chat-privacy">Questions are sent to a third-party model provider. Don’t include sensitive information.</p>
    </dialog>
  );
}
