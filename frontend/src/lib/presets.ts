export const STRENGTHS = [
  { id: "light", label: "Light", intensity: 35, hint: "Swaps clichés and stiff transitions. Keeps your sentences." },
  { id: "balanced", label: "Balanced", intensity: 60, hint: "Rephrases freely and varies the rhythm, same tone." },
  { id: "strong", label: "Strong", intensity: 90, hint: "Rewrites the most: more synonyms, splits and merges." },
] as const;

export type StrengthId = (typeof STRENGTHS)[number]["id"];

export const STYLE_OPTIONS = [
  { value: "academic", label: "Academic" },
  { value: "technical", label: "Technical" },
  { value: "conversational", label: "Conversational" },
  { value: "casual", label: "Casual" },
] as const;

export const STAGE_LABELS = {
  phrases: "Cliché phrases",
  transitions: "Transitions",
  contractions: "Contractions",
  synonyms: "Synonyms",
  rhythm: "Sentence rhythm",
} as const;
