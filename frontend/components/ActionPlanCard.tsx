"use client";

import { useEffect, useRef, useState } from "react";
import { fetchActionPlan } from "@/lib/api";
import { Markdown } from "@/components/Markdown";
import { ShareCard } from "@/components/ShareCard";
import type { ActionPlan, Persona } from "@/lib/types";

interface ActionPlanCardProps {
  persona: Persona;
  cityName: string;
}

export function ActionPlanCard({ persona, cityName }: ActionPlanCardProps) {
  const [plan, setPlan] = useState<ActionPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sharing, setSharing] = useState(false);
  const [shareError, setShareError] = useState<string | null>(null);
  const shareCardRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    fetchActionPlan(persona, cityName)
      .then((result) => {
        if (!cancelled) setPlan(result);
      })
      .catch(() => {
        if (!cancelled) setError("Couldn't reach PulseAtlas's agent. Is the backend running?");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [persona, cityName]);

  async function handleShare() {
    if (!plan || !shareCardRef.current || sharing) return;
    setSharing(true);
    setShareError(null);

    try {
      await document.fonts.ready;
      const { default: html2canvas } = await import("html2canvas");
      const canvas = await html2canvas(shareCardRef.current, {
        backgroundColor: "#10182b",
        scale: 2,
      });
      const blob: Blob | null = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
      if (!blob) throw new Error("canvas.toBlob returned null");

      const fileName = `pulseatlas-risk-plan-${cityName.toLowerCase().replace(/\s+/g, "-")}.png`;

      const nav = navigator as Navigator & { canShare?: (data: ShareData) => boolean };
      if (nav.canShare && typeof File !== "undefined") {
        const file = new File([blob], fileName, { type: "image/png" });
        if (nav.canShare({ files: [file] })) {
          await navigator.share({ files: [file], title: "My PulseAtlas risk plan" });
          return;
        }
      }

      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = fileName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      setShareError("Couldn't generate the share image.");
    } finally {
      setSharing(false);
    }
  }

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-heading text-lg font-semibold">Your action plan</h2>
        <span className="font-mono text-xs text-muted">
          {persona} &middot; {cityName}
        </span>
      </div>

      {loading ? <p className="font-mono text-sm text-muted">Building your plan&hellip;</p> : null}
      {error ? <p className="text-sm text-ember">{error}</p> : null}

      {!loading && !error && plan ? (
        <>
          <div className="mb-4 text-parchment/90">
            <Markdown>{plan.summary}</Markdown>
          </div>
          {plan.graph_fact ? (
            <div className="mb-4 flex items-start gap-2 rounded-lg border border-cyan/30 bg-cyan/10 p-3">
              <span aria-hidden className="mt-0.5 font-mono text-xs text-cyan">
                &#8981;
              </span>
              <div>
                <p className="font-mono text-[10px] uppercase tracking-wider text-cyan/80">
                  Grounded by the knowledge graph
                </p>
                <p className="text-sm text-parchment">{plan.graph_fact}</p>
              </div>
            </div>
          ) : null}
          {plan.action_items.length > 0 ? (
            <ol className="space-y-2">
              {plan.action_items.map((item, i) => (
                <li key={i} className="flex gap-3 rounded-lg border border-border bg-slate-raised p-3">
                  <span className="font-heading font-semibold text-cyan">{i + 1}</span>
                  <div className="flex-1 text-parchment/90">
                    <Markdown>{item}</Markdown>
                  </div>
                </li>
              ))}
            </ol>
          ) : null}
          {plan.grounded_in ? (
            <p className="mt-3 font-mono text-xs text-muted">Grounded in: {plan.grounded_in}</p>
          ) : null}

          <button
            type="button"
            onClick={handleShare}
            disabled={sharing}
            className="mt-4 w-full rounded-md border border-cyan/40 bg-cyan/15 px-4 py-2 text-sm font-medium text-cyan transition-colors hover:bg-cyan/25 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {sharing ? "Preparing image…" : "Share my risk plan"}
          </button>
          {shareError ? <p className="mt-2 text-xs text-ember">{shareError}</p> : null}

          {/* Off-screen render target for html2canvas -- laid out normally
              (not display:none) so it captures correctly, just moved out of
              the visible viewport. */}
          <div style={{ position: "fixed", top: 0, left: -99999, pointerEvents: "none" }} aria-hidden>
            <ShareCard ref={shareCardRef} persona={persona} cityName={cityName} plan={plan} />
          </div>
        </>
      ) : null}
    </div>
  );
}
