export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Style = "academic" | "conversational" | "casual" | "technical";

export type Stages = {
  phrases: boolean;
  transitions: boolean;
  contractions: boolean;
  synonyms: boolean;
  rhythm: boolean;
};

export const DEFAULT_STAGES: Stages = {
  phrases: true, transitions: true, contractions: true, synonyms: true, rhythm: true,
};

export type Settings = {
  intensity: number;
  style: Style;
  seed: number | null;
  protected_terms: string[];
  stages: Stages;
};

export type Change = { stage: string; before: string; after: string };

export type HumanizeResponse = {
  text: string;
  seed: number;
  changes: Change[];
  words_in: number;
  words_out: number;
  elapsed_ms: number;
};

export type ParagraphPair = {
  original: string;
  humanized: string;
  status: "rewritten" | "short" | "skipped";
};

export type DocumentResult = {
  filename: string;
  stats: {
    seed: number;
    paragraphs_total: number;
    paragraphs_rewritten: number;
    paragraphs_skipped: number;
    words_in: number;
    words_out: number;
    changes: number;
  };
  paragraphs: ParagraphPair[];
  file_base64: string;
};

async function errorMessage(res: Response): Promise<string> {
  const body = await res.json().catch(() => null);
  const detail = body?.detail;
  if (Array.isArray(detail)) return detail[0]?.msg ?? `Request failed (${res.status})`;
  return detail ?? `Request failed (${res.status})`;
}

async function call(url: string, init: RequestInit): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(url, init);
  } catch {
    throw new Error(`Can't reach the Humanize engine at ${API_URL}. Is the backend running?`);
  }
  if (!res.ok) throw new Error(await errorMessage(res));
  return res;
}

export async function humanizeText(text: string, s: Settings): Promise<HumanizeResponse> {
  const res = await call(`${API_URL}/v1/humanize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, ...s }),
  });
  return res.json();
}

export async function humanizeDocument(file: File, s: Settings): Promise<DocumentResult> {
  const form = new FormData();
  form.append("file", file);
  form.append("intensity", String(s.intensity));
  form.append("style", s.style);
  if (s.seed !== null) form.append("seed", String(s.seed));
  form.append("protected_terms", JSON.stringify(s.protected_terms));
  form.append("stages", JSON.stringify(s.stages));
  form.append("response", "json");
  const res = await call(`${API_URL}/v1/humanize/file`, { method: "POST", body: form });
  return res.json();
}
