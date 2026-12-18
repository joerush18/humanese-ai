"use client";

import { useRef } from "react";
import { STRENGTHS } from "@/lib/presets";

type Props = { intensity: number; onChange: (intensity: number) => void };

export default function StrengthPicker({ intensity, onChange }: Props) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  // The closest preset is "checked", so a custom intensity still shows a sensible selection.
  const current = STRENGTHS.reduce((best, s) =>
    Math.abs(s.intensity - intensity) < Math.abs(best.intensity - intensity) ? s : best);
  const index = STRENGTHS.indexOf(current);

  function onKeyDown(e: React.KeyboardEvent) {
    const step = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    const next = (index + step + STRENGTHS.length) % STRENGTHS.length;
    onChange(STRENGTHS[next].intensity);
    refs.current[next]?.focus();
  }

  return (
    <div>
      <span className="label" id="strength-label">Strength</span>
      <div className="segmented" role="radiogroup" aria-labelledby="strength-label" onKeyDown={onKeyDown}>
        {STRENGTHS.map((s, i) => (
          <button
            key={s.id}
            ref={(el) => { refs.current[i] = el; }}
            type="button"
            role="radio"
            aria-checked={s === current}
            tabIndex={s === current ? 0 : -1}
            onClick={() => onChange(s.intensity)}
          >
            {s.label}
          </button>
        ))}
      </div>
      <p className="hint" style={{ marginTop: 10 }}>{current.hint}</p>
    </div>
  );
}
