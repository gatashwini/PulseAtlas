"use client";

import { PERSONAS, type Persona } from "@/lib/types";

interface FilterBarProps {
  persona: Persona;
  onPersonaChange: (p: Persona) => void;
}

export function FilterBar({ persona, onPersonaChange }: FilterBarProps) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="font-mono text-xs uppercase tracking-wider text-muted">Persona</span>
      <div className="flex flex-wrap gap-1.5">
        {PERSONAS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => onPersonaChange(p)}
            aria-pressed={persona === p}
            className={`rounded-full border px-3 py-1.5 text-sm transition-colors ${
              persona === p
                ? "border-cyan bg-cyan/15 text-cyan"
                : "border-border text-parchment/80 hover:border-cyan/40 hover:text-parchment"
            }`}
          >
            {p}
          </button>
        ))}
      </div>
    </div>
  );
}
