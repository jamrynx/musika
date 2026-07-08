// app/advisor/page.tsx — chat with the market advisor
"use client";

import { useRef, useState } from "react";
import { api } from "@/lib/api";

type Msg = { role: "user" | "advisor"; text: string };

const SUGGESTIONS = [
  "I have 50 crates of tomatoes in Mutare, where should I sell?",
  "Is it a good time to sell maize or should I hold?",
  "Who is buying sugar beans right now?",
];

export default function AdvisorPage() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setMsgs((m) => [...m, { role: "user", text }]);
    setInput("");
    setBusy(true);
    try {
      const { answer } = await api.ask(text);
      setMsgs((m) => [...m, { role: "advisor", text: answer }]);
    } catch {
      setMsgs((m) => [...m, {
        role: "advisor",
        text: "The advisor can't be reached right now — check that the backend is running, then ask again.",
      }]);
    } finally {
      setBusy(false);
      setTimeout(() => bottom.current?.scrollIntoView({ behavior: "smooth" }), 50);
    }
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-6">
      <h1 className="font-display mb-1 text-xl">Market advisor</h1>
      <p className="mb-4 text-sm text-[var(--ink-soft)]">
        Ask in plain language. Answers are grounded in today&apos;s prices and open
        listings — always check transport cost before you commit.
      </p>

      <div className="panel min-h-[50vh] p-4">
        {msgs.length === 0 && (
          <div className="space-y-2">
            <p className="text-sm text-[var(--ink-soft)]">Try one of these:</p>
            {SUGGESTIONS.map((s) => (
              <button key={s} onClick={() => send(s)}
                      className="pill block text-left">
                {s}
              </button>
            ))}
          </div>
        )}
        <div className="space-y-3">
          {msgs.map((m, i) => (
            <div key={i} className={m.role === "user" ? "flex justify-end" : "flex"}>
              <div className={
                m.role === "user"
                  ? "max-w-[85%] rounded-xl bg-[#e7e3d3] px-3 py-2 text-sm"
                  : "board max-w-[85%] text-sm leading-relaxed"
              }>
                {m.text}
              </div>
            </div>
          ))}
          {busy && (
            <div className="board inline-block text-sm opacity-80">
              Checking today&apos;s prices…
            </div>
          )}
          <div ref={bottom} />
        </div>
      </div>

      <form className="mt-3 flex gap-2"
            onSubmit={(e) => { e.preventDefault(); send(input); }}>
        <input className="field flex-1" value={input} placeholder="e.g. Where should I sell my onions?"
               onChange={(e) => setInput(e.target.value)} />
        <button className="btn-primary" disabled={busy || !input.trim()}>Ask</button>
      </form>
    </main>
  );
}
