"use client";
import { useEffect, useRef, useState } from "react";
import { Citation, Msg } from "@/lib/api";

type Props = { msg: Msg; citations: Citation[] };

export function Message({ msg, citations }: Props) {
  const isUser = msg.role === "user";
  const [open, setOpen] = useState<number | null>(null);

  return (
    <div className={isUser ? "flex justify-end" : "flex justify-start"}>
      <div
        className={`relative max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
          isUser ? "bg-neutral-900 text-white" : "bg-white border border-neutral-200"
        }`}
      >
        {isUser
          ? msg.content
          : renderWithCitations(msg.content, citations, open, setOpen)}
      </div>
    </div>
  );
}

function renderWithCitations(
  text: string,
  citations: Citation[],
  open: number | null,
  setOpen: (id: number | null) => void,
) {
  const parts = text.split(/(\[\d+\])/g);
  return parts.map((p, i) => {
    const m = p.match(/^\[(\d+)\]$/);
    if (!m) return <span key={i}>{p}</span>;
    const id = Number(m[1]);
    const cite = citations.find((c) => c.id === id);
    return (
      <CiteBadge
        key={i}
        id={id}
        cite={cite}
        isOpen={open === id}
        onToggle={() => setOpen(open === id ? null : id)}
      />
    );
  });
}

function CiteBadge({
  id,
  cite,
  isOpen,
  onToggle,
}: {
  id: number;
  cite: Citation | undefined;
  isOpen: boolean;
  onToggle: () => void;
}) {
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    function handleClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        onToggle();
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [isOpen, onToggle]);

  return (
    <span ref={ref} className="relative inline-block">
      <button
        onClick={onToggle}
        title="Voir l'extrait source"
        className={`mx-0.5 rounded px-1 text-xs font-semibold transition-colors ${
          isOpen
            ? "bg-blue-600 text-white"
            : "bg-blue-100 text-blue-700 hover:bg-blue-200"
        }`}
      >
        {id}
      </button>

      {isOpen && cite && (
        <span className="absolute bottom-full left-0 z-50 mb-2 block w-72 rounded-xl border border-neutral-200 bg-white p-3 shadow-lg">
          <span className="mb-1 block text-[11px] font-semibold text-neutral-500">
            {cite.filename} · page {cite.page}
          </span>
          <span className="block max-h-40 overflow-y-auto text-xs leading-relaxed text-neutral-700">
            {cite.text}
          </span>
        </span>
      )}
    </span>
  );
}
