"use client";
import { useState } from "react";
import { Doc } from "@/lib/api";
import { Uploader } from "@/components/Uploader";
import { Chat } from "@/components/Chat";

export default function Home() {
  const [docs, setDocs] = useState<Doc[]>([]);

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <header className="mb-6">
        <h1 className="text-2xl font-bold">Chat avec vos PDF</h1>
        <p className="text-sm text-neutral-500">Réponses sourcées et vérifiables, en streaming.</p>
      </header>

      {docs.length === 0 ? (
        <Uploader onReady={setDocs} />
      ) : (
        <>
          <div className="mb-4 flex flex-wrap items-center gap-2">
            {docs.map((d) => (
              <span key={d.doc_id}
                className="rounded-full bg-neutral-200 px-3 py-1 text-xs text-neutral-700">
                {d.filename} · {d.pages} p · {d.chunks} extraits
              </span>
            ))}
            <button onClick={() => setDocs([])}
              className="text-xs text-neutral-500 underline hover:text-neutral-800">
              Réinitialiser
            </button>
          </div>
          <Chat docs={docs} />
        </>
      )}
    </main>
  );
}
