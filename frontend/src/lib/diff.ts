export type DiffPart = { kind: "same" | "add" | "del"; text: string };

const MAX_CELLS = 400_000; // guard the O(n·m) table on very long paragraphs

/** Word-level diff (LCS). Whitespace is attached to the word before it. */
export function diffWords(before: string, after: string): DiffPart[] {
  const a = before.match(/\S+\s*/g) ?? [];
  const b = after.match(/\S+\s*/g) ?? [];
  const key = (w: string) => w.trim();

  if (a.length * b.length > MAX_CELLS) {
    return [{ kind: "del", text: before }, { kind: "add", text: after }];
  }

  // lcs[i][j] = LCS length of a[i:] and b[j:]
  const lcs = Array.from({ length: a.length + 1 }, () => new Uint32Array(b.length + 1));
  for (let i = a.length - 1; i >= 0; i--) {
    for (let j = b.length - 1; j >= 0; j--) {
      lcs[i][j] = key(a[i]) === key(b[j]) ? lcs[i + 1][j + 1] + 1 : Math.max(lcs[i + 1][j], lcs[i][j + 1]);
    }
  }

  const parts: DiffPart[] = [];
  const push = (kind: DiffPart["kind"], text: string) => {
    const last = parts[parts.length - 1];
    if (last?.kind === kind) last.text += text;
    else parts.push({ kind, text });
  };
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    if (key(a[i]) === key(b[j])) {
      push("same", b[j]);
      i++;
      j++;
    } else if (lcs[i + 1][j] >= lcs[i][j + 1]) {
      push("del", a[i++]);
    } else {
      push("add", b[j++]);
    }
  }
  while (i < a.length) push("del", a[i++]);
  while (j < b.length) push("add", b[j++]);
  return parts;
}

/** Words in `after` that are new compared with `before`. */
export function changedWordCount(before: string, after: string): number {
  return diffWords(before, after)
    .filter((p) => p.kind === "add")
    .reduce((n, p) => n + (p.text.match(/\S+/g)?.length ?? 0), 0);
}

export const countWords = (s: string) => s.match(/\S+/g)?.length ?? 0;
