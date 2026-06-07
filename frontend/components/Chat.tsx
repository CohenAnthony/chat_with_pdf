"use client";
import { useState } from "react";
import { Citation, Doc, Msg, fetchSuggestions, streamChat } from "@/lib/api";
import { Message } from "./Message";

export function Chat({ docs }: { docs: Doc[] }) {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [tips, setTips] = useState<string[]>([]);
  const docIds = docs.map((d) => d.doc_id);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setTips([]);
    const history: Msg[] = [...messages, { role: "user", content: text }];
    setMessages([...history, { role: "assistant", content: "", citations: [] }]);
    setInput("");
    setBusy(true);
    let answer = "";
    const update = (patch: Partial<Msg>) =>
      setMessages((m) => m.map((x, i) => (i === m.length - 1 ? { ...x, ...patch } : x)));
    await streamChat(docIds, history, {
      onCitations: (c: Citation[]) => update({ citations: c }),
      onToken: (t) => { answer += t; update({ content: answer }); },
      onError: (msg) => update({ content: `⚠️ ${msg}` }),
    });
    setBusy(false);
    if (answer) setTips(await fetchSuggestions(text, answer));
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="space-y-4">
        {messages.length === 0 && (
          <p className="text-center text-sm text-neutral-400">Posez une question sur vos documents.</p>
        )}
        {messages.map((m, i) => (
          <Message key={i} msg={m} citations={m.citations ?? []} />
        ))}
      </div>

      {tips.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {tips.map((t, i) => (
            <button key={i} onClick={() => send(t)}
              className="rounded-full border border-neutral-300 bg-white px-3 py-1 text-xs text-neutral-700 hover:bg-neutral-100">
              {t}
            </button>
          ))}
        </div>
      )}

      <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="flex gap-2">
        <input value={input} onChange={(e) => setInput(e.target.value)} disabled={busy}
          placeholder="Votre question…"
          className="flex-1 rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500" />
        <button disabled={busy || !input.trim()}
          className="rounded-lg bg-neutral-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-40">
          {busy ? "…" : "Envoyer"}
        </button>
      </form>
    </div>
  );
}
