export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type Doc = { doc_id: string; filename: string; pages: number; chunks: number };
export type Citation = {
  id: number; doc_id: string; filename: string; page: number; text: string; score: number;
};
export type Msg = { role: "user" | "assistant"; content: string; citations?: Citation[] };

export async function uploadPdfs(files: File[]): Promise<Doc[]> {
  const fd = new FormData();
  files.forEach((f) => fd.append("files", f));
  const res = await fetch(`${API}/upload`, { method: "POST", body: fd });
  if (!res.ok) throw new Error((await res.json()).detail || "Échec de l'import.");
  return (await res.json()).documents;
}

export async function fetchSuggestions(question: string, answer: string): Promise<string[]> {
  try {
    const res = await fetch(`${API}/suggest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, answer }),
    });
    return res.ok ? (await res.json()).suggestions : [];
  } catch {
    return [];
  }
}

type Handlers = {
  onCitations: (c: Citation[]) => void;
  onToken: (t: string) => void;
  onError: (m: string) => void;
};

export async function streamChat(
  docIds: string[], messages: Msg[], h: Handlers, signal?: AbortSignal,
) {
  const res = await fetch(`${API}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ doc_ids: docIds, messages }),
    signal,
  });
  if (!res.ok || !res.body) return h.onError("Le serveur est indisponible.");
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const blocks = buf.split("\n\n");
    buf = blocks.pop() || "";
    for (const block of blocks) dispatch(block, h);
  }
}

function dispatch(block: string, h: Handlers) {
  const ev = block.match(/event: (.*)/)?.[1];
  const data = block.match(/data: (.*)/s)?.[1];
  if (!ev || !data) return;
  if (ev === "citations") h.onCitations(JSON.parse(data).citations);
  else if (ev === "token") h.onToken(JSON.parse(data).t);
  else if (ev === "error") h.onError(JSON.parse(data).message);
}
