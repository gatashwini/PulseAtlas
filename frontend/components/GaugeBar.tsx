interface GaugeSegment {
  upTo: number; // inclusive upper bound of this band, in raw value units
  color: string;
}

interface GaugeBarProps {
  title: string;
  valueLabel: string;
  value: number;
  max: number;
  segments: GaugeSegment[]; // must cover 0..max in ascending upTo order
  categoryLabel: string;
  categoryColor: string;
}

export function GaugeBar({ title, valueLabel, value, max, segments, categoryLabel, categoryColor }: GaugeBarProps) {
  const pct = Math.min(100, Math.max(0, (value / max) * 100));
  const bands = segments.map((s, i) => ({
    from: i === 0 ? 0 : segments[i - 1].upTo,
    to: s.upTo,
    color: s.color,
  }));

  return (
    <div className="rounded-lg border border-border bg-slate-raised/40 p-3">
      <p className="font-mono text-[11px] uppercase tracking-wider text-muted">{title}</p>
      <p className="mt-1 font-heading text-xl font-semibold text-parchment">{valueLabel}</p>
      <div className="relative mt-2 h-2 w-full rounded-full">
        <div className="absolute inset-0 flex overflow-hidden rounded-full">
          {bands.map((b) => (
            <div key={b.to} style={{ width: `${((b.to - b.from) / max) * 100}%`, backgroundColor: b.color, opacity: 0.22 }} />
          ))}
        </div>
        <div
          className="absolute inset-y-0 left-0 rounded-full transition-all duration-500 ease-out"
          style={{ width: `${pct}%`, backgroundColor: categoryColor }}
        />
        {/* threshold ticks -- always visible on top of the fill, so the scale reads even when the fill covers every band */}
        {bands.slice(0, -1).map((b) => (
          <div
            key={`tick-${b.to}`}
            className="absolute inset-y-0 w-px bg-navy/70"
            style={{ left: `${(b.to / max) * 100}%` }}
          />
        ))}
      </div>
      <p className="mt-1.5 text-xs font-medium" style={{ color: categoryColor }}>
        {categoryLabel}
      </p>
    </div>
  );
}

export function GaugeBarSkeleton({ title }: { title: string }) {
  return (
    <div className="rounded-lg border border-border bg-slate-raised/40 p-3">
      <p className="font-mono text-[11px] uppercase tracking-wider text-muted">{title}</p>
      <p className="mt-2 text-sm text-muted">Loading&hellip;</p>
    </div>
  );
}
