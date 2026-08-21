import { forwardRef } from "react";
import { Markdown } from "@/components/Markdown";
import type { ActionPlan, Persona } from "@/lib/types";

interface ShareCardProps {
  persona: Persona;
  cityName: string;
  plan: ActionPlan;
}

// Plain hex/rgba here, deliberately not Tailwind's opacity-modifier classes
// (border-cyan/40 etc.) -- those compile to color-mix(), which html2canvas
// can misparse. This template is captured as an image, so visual fidelity
// matters more than reusing utility classes.
const C = {
  navy: "#10182b",
  slateRaised: "#223151",
  parchment: "#f1eee6",
  muted: "#8b93a6",
  cyan: "#5ec8d8",
  border: "rgba(241, 238, 230, 0.14)",
};

export const ShareCard = forwardRef<HTMLDivElement, ShareCardProps>(function ShareCard(
  { persona, cityName, plan },
  ref
) {
  return (
    <div
      ref={ref}
      className="font-body"
      style={{ width: 1080, padding: 72, backgroundColor: C.navy, color: C.parchment, boxSizing: "border-box" }}
    >
      <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between" }}>
        <span className="font-heading" style={{ fontSize: 34, fontWeight: 700, color: C.parchment }}>
          PulseAtlas
        </span>
        <span className="font-mono" style={{ fontSize: 14, color: C.muted, textTransform: "uppercase", letterSpacing: 1 }}>
          Your action plan
        </span>
      </div>

      <div style={{ height: 1, backgroundColor: C.border, margin: "24px 0 32px" }} />

      <p className="font-mono" style={{ fontSize: 15, color: C.cyan, textTransform: "uppercase", letterSpacing: 1, marginBottom: 40 }}>
        {persona} &middot; {cityName}
      </p>

      <div style={{ display: "flex", flexDirection: "column", gap: 16, marginBottom: 40 }}>
        {plan.action_items.map((item, i) => (
          <div
            key={i}
            style={{
              display: "flex",
              gap: 16,
              padding: 20,
              backgroundColor: C.slateRaised,
              border: `1px solid ${C.border}`,
              borderRadius: 12,
            }}
          >
            <span className="font-heading" style={{ fontSize: 22, fontWeight: 700, color: C.cyan, flexShrink: 0 }}>
              {i + 1}
            </span>
            <div style={{ fontSize: 18, lineHeight: 1.5, color: C.parchment }}>
              <Markdown>{item}</Markdown>
            </div>
          </div>
        ))}
      </div>

      {plan.grounded_in ? (
        <p className="font-mono" style={{ fontSize: 13, color: C.muted, marginBottom: 40 }}>
          Sources: {plan.grounded_in}
        </p>
      ) : null}

      <div style={{ height: 1, backgroundColor: C.border, margin: "0 0 24px" }} />

      <p className="font-mono" style={{ fontSize: 12, color: C.muted, textAlign: "center" }}>
        Grounded in ECMWF / Copernicus data &middot; pulseatlas
      </p>
    </div>
  );
});
