"use client";

import { useEffect, useRef, useState } from "react";
import { AlertCircle, Check, Copy, RotateCw, Sparkles, X } from "lucide-react";
import { humanizeText } from "@/lib/api";
import { countWords } from "@/lib/diff";
import { useSettings } from "@/lib/useSettings";
import AdvancedSettings from "./AdvancedSettings";
import StrengthPicker from "./StrengthPicker";
import WordDiff from "./WordDiff";

type Para = { original: string; humanized: string; busy: boolean };

const MAX_CHARS = 50_000;
const splitParagraphs = (s: string) => s.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean);
const randomSeed = () => Math.floor(Math.random() * 2 ** 31);

export default function Humanizer() {
  const { intensity, setIntensity, advanced, settings } = useSettings();
  const [text, setText] = useState("");
  const [paras, setParas] = useState<Para[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showChanges, setShowChanges] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 1600);
    return () => clearTimeout(t);
  }, [toast]);

  const words = countWords(text);
  const tooLong = text.length > MAX_CHARS;
  const canRun = text.trim().length > 0 && !tooLong && !loading;

  async function run() {
    if (!canRun) return;
    const originals = splitParagraphs(text);
    setLoading(true);
    setError(null);
    try {
      // One request for the whole draft; the engine keeps blank lines, so paragraphs line up.
      const r = await humanizeText(originals.join("\n\n"), settings());
      const out = r.text.split(/\n\s*\n/);
      setParas(originals.map((o, i) => ({ original: o, humanized: (out[i] ?? o).trim(), busy: false })));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function rerun(i: number) {
    setParas((ps) => ps.map((p, j) => (j === i ? { ...p, busy: true } : p)));
    try {
      const r = await humanizeText(paras[i].original, settings(randomSeed()));
      setParas((ps) => ps.map((p, j) => (j === i ? { ...p, humanized: r.text.trim(), busy: false } : p)));
    } catch (e) {
      setParas((ps) => ps.map((p, j) => (j === i ? { ...p, busy: false } : p)));
      setError(e instanceof Error ? e.message : "Something went wrong.");
    }
  }

  async function copy(value: string, what: string) {
    await navigator.clipboard.writeText(value);
    setToast(`${what} copied`);
  }

  function clear() {
    setText("");
    setParas([]);
    setError(null);
    textareaRef.current?.focus();
  }

  return (
    <div className="humanizer">
      <div className="stack">
        <div className="card editor">
          <div className="card-head">
            <label htmlFor="draft">Your text</label>
            <button type="button" className="btn btn-sm" onClick={clear} disabled={!text}>
              <X size={15} aria-hidden /> Clear
            </button>
          </div>
          <textarea
            id="draft"
            ref={textareaRef}
            className="doc-text"
            placeholder="Paste a draft here. Separate paragraphs with a blank line."
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                e.preventDefault();
                run();
              }
            }}
            aria-describedby="draft-count"
          />
          <div className="card-foot" id="draft-count">
            <span>{words.toLocaleString()} {words === 1 ? "word" : "words"}</span>
            <span style={tooLong ? { color: "var(--danger)" } : undefined}>
              {tooLong ? `Too long: ${text.length.toLocaleString()} / ${MAX_CHARS.toLocaleString()} characters` : "Up to 10,000 words"}
            </span>
          </div>
        </div>

        <StrengthPicker intensity={intensity} onChange={setIntensity} />
        <AdvancedSettings {...advanced} />

        <div>
          <button type="button" className="btn btn-primary btn-lg btn-block" onClick={run} disabled={!canRun}>
            {loading ? <RotateCw size={17} className="spin" aria-hidden /> : <Sparkles size={17} aria-hidden />}
            {loading ? "Humanizing…" : "Humanize"}
          </button>
          <p className="shortcut">or press ⌘ Enter</p>
        </div>
      </div>

      <section aria-label="Result" aria-busy={loading}>
        <div className="result-bar">
          <label className="switch">
            <input type="checkbox" role="switch" checked={showChanges} disabled={!paras.length}
                   onChange={(e) => setShowChanges(e.target.checked)} />
            Show changes
          </label>
          <button type="button" className="btn btn-outline" disabled={!paras.length}
                  onClick={() => copy(paras.map((p) => p.humanized).join("\n\n"), "All text")}>
            <Copy size={15} aria-hidden /> Copy all
          </button>
        </div>

        {error && (
          <p className="error" role="alert" style={{ marginBottom: 14 }}>
            <AlertCircle size={16} aria-hidden style={{ flexShrink: 0, marginTop: 2 }} />
            {error}
          </p>
        )}

        {loading ? (
          <div className="card para-card" aria-label="Loading">
            <div className="skeleton" style={{ width: "30%", marginBottom: 18 }} />
            <div className="skeleton" style={{ marginBottom: 10 }} />
            <div className="skeleton" style={{ marginBottom: 10 }} />
            <div className="skeleton" style={{ width: "70%" }} />
          </div>
        ) : paras.length ? (
          <div className="result-list" aria-live="polite">
            {paras.map((p, i) => (
              <article key={i} className="card para-card">
                <div className="para-head">
                  <span>Paragraph {i + 1}</span>
                  <span style={{ display: "flex", gap: 4 }}>
                    <button type="button" className="btn btn-sm" onClick={() => copy(p.humanized, `Paragraph ${i + 1}`)}
                            aria-label={`Copy paragraph ${i + 1}`}>
                      <Copy size={14} aria-hidden />
                    </button>
                    <button type="button" className="btn btn-sm" onClick={() => rerun(i)} disabled={p.busy}>
                      <RotateCw size={14} className={p.busy ? "spin" : undefined} aria-hidden /> Re-run
                    </button>
                  </span>
                </div>
                {showChanges ? (
                  <WordDiff before={p.original} after={p.humanized} />
                ) : (
                  <p className="doc-text" style={{ opacity: p.busy ? 0.5 : 1 }}>{p.humanized}</p>
                )}
              </article>
            ))}
          </div>
        ) : (
          <div className="empty">
            <Sparkles size={28} strokeWidth={1.5} aria-hidden />
            <strong>Your rewrite appears here</strong>
            <span>Each paragraph comes back on its own card, so you can re-run or copy just the one you need.</span>
          </div>
        )}
      </section>

      {toast && (
        <div className="toast" role="status">
          <Check size={14} aria-hidden style={{ verticalAlign: "-2px", marginRight: 6 }} />
          {toast}
        </div>
      )}
    </div>
  );
}
