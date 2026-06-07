"use client";
import { useState } from "react";
import { Doc, uploadPdfs } from "@/lib/api";

export function Uploader({ onReady }: { onReady: (docs: Doc[]) => void }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handle(files: FileList | null) {
    if (!files?.length) return;
    if (files.length > 3) return setError("Maximum 3 PDF à la fois.");
    setError("");
    setLoading(true);
    try {
      onReady(await uploadPdfs(Array.from(files)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur inconnue.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="rounded-xl border border-dashed border-neutral-300 bg-white p-8 text-center">
      <h2 className="text-lg font-semibold">Importez 1 à 3 PDF</h2>
      <p className="mt-1 text-sm text-neutral-500">Jusqu'à 50 pages par document.</p>
      <label className="mt-4 inline-block cursor-pointer rounded-lg bg-neutral-900 px-4 py-2 text-sm font-medium text-white hover:bg-neutral-700">
        {loading ? "Indexation en cours…" : "Choisir des fichiers"}
        <input type="file" accept="application/pdf" multiple hidden
          disabled={loading} onChange={(e) => handle(e.target.files)} />
      </label>
      {error && <p className="mt-3 text-sm text-red-600">{error}</p>}
    </div>
  );
}
