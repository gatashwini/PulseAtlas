"use client";

import { useEffect, useState } from "react";
import { fetchOscillationCache } from "@/lib/api";
import { mergeLiveOscillationCache, OSCILLATION_STATUS } from "@/lib/mockData";
import type { OscillationPhase } from "@/lib/types";

const PHASE_STYLE: Record<OscillationPhase, { icon: string; label: string; className: string }> = {
  calm: { icon: "●", label: "Calm", className: "text-cyan border-cyan/40 bg-cyan/10" },
  watch: { icon: "▲", label: "Watch", className: "text-muted border-muted/40 bg-muted/10" },
  alert: { icon: "▲", label: "Active", className: "text-ember border-ember/40 bg-ember/10" },
};

export function OscillationWatchCard() {
  // Starts with the static fixture so the card renders immediately, then
  // swaps in live Nino 3.4 / DMI readings if the n8n weekly pull has ever
  // written a cache -- silently stays on the fixture otherwise (see
  // fetchOscillationCache/mergeLiveOscillationCache for why that's not an
  // error state).
  const [status, setStatus] = useState(OSCILLATION_STATUS);
  const [isLive, setIsLive] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchOscillationCache().then((cache) => {
      if (cancelled || !cache) return;
      setStatus(mergeLiveOscillationCache(OSCILLATION_STATUS, cache));
      setIsLive(true);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div>
          <h2 className="font-heading text-lg font-semibold">Climate Oscillation Watch</h2>
          <p className="text-sm text-muted">Live index state, not a this-week forecast</p>
        </div>
        {isLive ? (
          <span className="flex items-center gap-1.5 rounded-full border border-cyan/40 bg-cyan/10 px-2.5 py-1 text-xs font-medium text-cyan">
            <span aria-hidden>●</span>
            n8n live
          </span>
        ) : null}
      </div>

      {/* max-h + scroll -- 7 oscillations stacked at full size would dwarf
          the hero card it sits beside in the 2-column grid; a bounded,
          scrollable list keeps that pairing visually balanced. */}
      <div className="flex max-h-[420px] flex-col gap-3 overflow-y-auto pr-1">
        {status.map((o) => {
          const style = PHASE_STYLE[o.phase];
          return (
            <div key={o.indexName} className="border-t border-border pt-3 first:border-t-0 first:pt-0">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <p className="font-medium text-parchment">{o.label}</p>
                  <p className="font-mono text-xs text-muted">{o.indexName}</p>
                </div>
                <span
                  className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${style.className}`}
                >
                  <span aria-hidden>{style.icon}</span>
                  {style.label}
                </span>
              </div>
              <p className="mt-1.5 font-mono text-xl font-semibold text-parchment">
                {o.value > 0 ? "+" : ""}
                {o.value} <span className="text-sm font-normal text-muted">{o.unit}</span>
              </p>
              <p className="mt-1 text-sm text-parchment/80">{o.note}</p>
              <p className="mt-1 font-mono text-xs text-muted">as of {o.asOf}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
