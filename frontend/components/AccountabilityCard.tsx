"use client";

import { useEffect, useState } from "react";
import { fetchAccountabilityExample } from "@/lib/api";
import type { AccountabilityExample } from "@/lib/types";

function VerdictBadge({ verdict }: { verdict: string }) {
  const called = verdict.toLowerCase().includes("correct");
  const className = called
    ? "text-cyan border-cyan/40 bg-cyan/10"
    : "text-ember border-ember/40 bg-ember/10";
  return (
    <span className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${className}`}>
      <span aria-hidden>{called ? "●" : "▲"}</span>
      {called ? "Called correctly" : "Missed"}
    </span>
  );
}

export function AccountabilityCard() {
  const [example, setExample] = useState<AccountabilityExample | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAccountabilityExample()
      .then(setExample)
      .catch(() => setError("Couldn't reach PulseAtlas's agent. Is the backend running?"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <h2 className="font-heading text-lg font-semibold">Accountability record</h2>
      <p className="mb-4 text-sm text-muted">A past statement, checked against what happened</p>

      {loading ? <p className="font-mono text-sm text-muted">Loading a record&hellip;</p> : null}
      {error ? <p className="text-sm text-ember">{error}</p> : null}

      {!loading && !error && example ? (
        <div className="flex flex-col gap-4">
          <div className="flex items-start justify-between gap-3">
            <p className="font-mono text-[10px] uppercase tracking-wider text-muted">Verdict</p>
            <VerdictBadge verdict={example.verdict} />
          </div>
          <div>
            <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-muted">Statement</p>
            <p className="text-sm text-parchment/90">{example.statement}</p>
          </div>
          <div>
            <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-muted">Outcome</p>
            <p className="text-sm text-parchment/90">{example.outcome}</p>
          </div>
          <p className="font-mono text-xs text-muted">Source: {example.source}</p>
        </div>
      ) : null}
    </div>
  );
}
