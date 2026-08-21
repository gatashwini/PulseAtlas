import { categorizeHeatStress, getClimatologyForLocation } from "@/lib/mockData";
import type { GeoLocation, HeatStressCategory } from "@/lib/types";

interface WeatherMoodProps {
  location: GeoLocation;
  currentC: number;
}

// Distinct icon per category too, not just color -- so the state reads even
// without color (colorblind, grayscale print, etc.), matching the badge
// pattern already used in OscillationWatchCard/AccountabilityCard.
const CATEGORY_STYLE: Record<HeatStressCategory, { icon: string; className: string }> = {
  calm: { icon: "●", className: "border-cyan/40 bg-cyan/10 text-cyan" }, // ●
  elevated: { icon: "◆", className: "border-amber/40 bg-amber/10 text-amber" }, // ◆
  intense: { icon: "▲", className: "border-ember/40 bg-ember/10 text-ember" }, // ▲
};

export function WeatherMood({ location, currentC }: WeatherMoodProps) {
  const { normalC, heatwaveThresholdC } = getClimatologyForLocation(location);
  const { category, label } = categorizeHeatStress(currentC, normalC, heatwaveThresholdC);
  const { icon, className } = CATEGORY_STYLE[category];

  return (
    <div
      className={`mt-3 inline-flex items-center gap-2 rounded-full border px-3 py-1 transition-colors duration-500 ease-out ${className}`}
    >
      <span aria-hidden>{icon}</span>
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}
