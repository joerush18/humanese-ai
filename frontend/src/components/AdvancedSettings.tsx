"use client";

import { ChevronRight } from "lucide-react";
import type { Stages, Style } from "@/lib/api";
import { STAGE_LABELS, STYLE_OPTIONS } from "@/lib/presets";

type Props = {
  style: Style;
  onStyle: (s: Style) => void;
  terms: string;
  onTerms: (t: string) => void;
  seed: string;
  onSeed: (s: string) => void;
  stages: Stages;
  onStages: (s: Stages) => void;
};

export default function AdvancedSettings(p: Props) {
  return (
    <details className="advanced">
      <summary>
        <ChevronRight size={15} aria-hidden />
        Style, protected terms and more
      </summary>
      <div className="advanced-body">
        <div>
          <label className="label" htmlFor="style">Writing style</label>
          <select id="style" className="select" value={p.style} onChange={(e) => p.onStyle(e.target.value as Style)}>
            {STYLE_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="seed">Seed</label>
          <input id="seed" className="input" type="number" min={0} inputMode="numeric" placeholder="Random"
                 value={p.seed} onChange={(e) => p.onSeed(e.target.value)} aria-describedby="seed-hint" />
          <p className="hint" id="seed-hint" style={{ marginTop: 6 }}>Same seed and text give the same result.</p>
        </div>
        <div className="full">
          <label className="label" htmlFor="terms">Protected terms</label>
          <input id="terms" className="input" type="text" placeholder="Acme, BERT, Section 4.2"
                 value={p.terms} onChange={(e) => p.onTerms(e.target.value)} aria-describedby="terms-hint" />
          <p className="hint" id="terms-hint" style={{ marginTop: 6 }}>Comma-separated. These are never changed.</p>
        </div>
        <fieldset className="full" style={{ border: 0 }}>
          <legend className="label">Rewrite steps</legend>
          <div className="checks">
            {(Object.keys(STAGE_LABELS) as (keyof Stages)[]).map((k) => (
              <label key={k}>
                <input type="checkbox" checked={p.stages[k]}
                       onChange={(e) => p.onStages({ ...p.stages, [k]: e.target.checked })} />
                {STAGE_LABELS[k]}
              </label>
            ))}
          </div>
        </fieldset>
      </div>
    </details>
  );
}
