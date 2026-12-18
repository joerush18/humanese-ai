"use client";

import { useState } from "react";
import { DEFAULT_STAGES, type Settings, type Stages, type Style } from "./api";

/** Shared rewrite settings for the Humanizer and Documents pages. */
export function useSettings(initialIntensity = 60) {
  const [intensity, setIntensity] = useState(initialIntensity);
  const [style, setStyle] = useState<Style>("academic");
  const [terms, setTerms] = useState("");
  const [seed, setSeed] = useState("");
  const [stages, setStages] = useState<Stages>(DEFAULT_STAGES);

  const settings = (overrideSeed?: number | null): Settings => ({
    intensity,
    style,
    seed: overrideSeed !== undefined ? overrideSeed : seed.trim() === "" ? null : Number(seed),
    protected_terms: terms.split(",").map((t) => t.trim()).filter(Boolean),
    stages,
  });

  return {
    intensity, setIntensity,
    advanced: { style, onStyle: setStyle, terms, onTerms: setTerms, seed, onSeed: setSeed, stages, onStages: setStages },
    settings,
  };
}
