"use client";

import { useEffect, useRef, useState } from "react";
import { AlertCircle, ChevronRight, Download, FileText, Upload, X } from "lucide-react";
import { humanizeDocument, type DocumentResult } from "@/lib/api";
import { changedWordCount, countWords } from "@/lib/diff";
import { useSettings } from "@/lib/useSettings";
import AdvancedSettings from "./AdvancedSettings";
import WordDiff from "./WordDiff";

const MAX_BYTES = 15 * 1024 * 1024;

function formatSize(bytes: number) {
  return bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function checkFile(file: File): string | null {
  if (!file.name.toLowerCase().endsWith(".docx")) return "Only Word documents (.docx) are supported.";
  if (file.size > MAX_BYTES) return "That file is larger than 15 MB.";
  return null;
}

function download(result: DocumentResult) {
  const bytes = Uint8Array.from(atob(result.file_base64), (c) => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes], {
    type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  }));
  const a = Object.assign(document.createElement("a"), { href: url, download: result.filename });
  a.click();
  URL.revokeObjectURL(url);
}

export default function Documents() {
  const { intensity, setIntensity, advanced, settings } = useSettings();
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<DocumentResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [font, setFont] = useState<"serif" | "sans">("serif");
  const inputRef = useRef<HTMLInputElement>(null);
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const d = dialogRef.current;
    if (!d) return;
    if (file && !loading && !d.open) d.showModal();
    if ((!file || loading) && d.open) d.close();
  }, [file, loading]);

  function pick(f: File | undefined) {
    if (!f) return;
    const problem = checkFile(f);
    setError(problem);
    setFile(problem ? null : f);
  }

  async function start() {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      setResult(await humanizeDocument(file, settings()));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setLoading(false);
      setFile(null);
    }
  }

  function reset() {
    setResult(null);
    setError(null);
    inputRef.current?.click();
  }

  const pct = `${intensity}%`;

  // ---------- Review ----------
  if (result) {
    const rewritten = result.paragraphs.filter((p) => p.status === "rewritten");
    const total = rewritten.reduce((n, p) => n + countWords(p.original), 0);
    const changed = rewritten.reduce((n, p) => n + changedWordCount(p.original, p.humanized), 0);
    return (
      <div className="page" data-font={font}>
        <header className="page-head">
          <p className="crumb">Documents</p>
          <h1>{result.filename.replace(/-humanized\.docx$/, ".docx")}</h1>
        </header>
        <div className="review-tools">
          <div className="segmented segmented-sm" role="radiogroup" aria-label="Reading font">
            {(["serif", "sans"] as const).map((f) => (
              <button key={f} type="button" role="radio" aria-checked={font === f} onClick={() => setFont(f)}>
                {f === "serif" ? "Serif" : "Sans"}
              </button>
            ))}
          </div>
        </div>

        <div className="review">
          <div className="review-row head" aria-hidden>
            <div>Original</div>
            <div>Humanized</div>
          </div>
          {result.paragraphs.map((p, i) => {
            const kept = p.status !== "rewritten";
            const tag = p.status === "short" ? "Short line, kept as-is" : "Has links, fields or images, kept as-is";
            return (
              <div className="review-row" key={i}>
                <div>
                  {kept && <span className="tag">{tag}</span>}
                  <p className={`doc-text${kept ? " kept" : ""}`}>{p.original}</p>
                </div>
                <div>
                  {kept && <span className="tag">{tag}</span>}
                  <p className={`doc-text${kept ? " kept" : ""}`}>{p.humanized}</p>
                  {!kept && p.original !== p.humanized && (
                    <details className="changes-toggle">
                      <summary><ChevronRight size={14} aria-hidden /> Show changes</summary>
                      <WordDiff before={p.original} after={p.humanized} />
                    </details>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <div className="summary-bar">
          <span>
            {changed.toLocaleString()} / {total.toLocaleString()} words changed
            {total ? ` · ${Math.round((changed / total) * 100)}%` : ""}
          </span>
          <span style={{ display: "flex", gap: 8 }}>
            <button type="button" className="btn btn-outline" onClick={reset}>
              <Upload size={16} aria-hidden /> Upload another
            </button>
            <button type="button" className="btn btn-primary" onClick={() => download(result)}>
              <Download size={16} aria-hidden /> Download .docx
            </button>
          </span>
        </div>
        <input ref={inputRef} type="file" accept=".docx" className="sr-only" tabIndex={-1}
               onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
        {renderDialog()}
      </div>
    );
  }

  // ---------- Upload ----------
  return (
    <div className="page-narrow">
      <header className="page-head">
        <h1>Documents</h1>
        <p>Upload a Word document, check each paragraph, and download it with your formatting intact.</p>
      </header>

      <div className="upload-row">
        <span className="hint" style={{ fontSize: 14 }}>
          Word documents up to 15 MB. Files are processed in memory and never stored.
        </span>
        <button type="button" className="btn btn-primary" onClick={() => inputRef.current?.click()} disabled={loading}>
          <Upload size={16} aria-hidden /> Upload .docx
        </button>
      </div>

      {error && (
        <p className="error" role="alert" style={{ marginBottom: 16 }}>
          <AlertCircle size={16} aria-hidden style={{ flexShrink: 0, marginTop: 2 }} />
          {error}
        </p>
      )}

      <div
        className="dropzone"
        data-active={dragging}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files[0]); }}
      >
        {loading ? (
          <div style={{ width: "min(320px, 100%)" }} role="status">
            <strong>Humanizing your document…</strong>
            <p className="hint" style={{ margin: "6px 0 16px" }}>Rewriting paragraph by paragraph and keeping your formatting.</p>
            <div className="progress"><span /></div>
          </div>
        ) : (
          <>
            <FileText size={30} strokeWidth={1.5} aria-hidden />
            <strong>Drop a .docx file here</strong>
            <span>
              or{" "}
              <button type="button" className="btn btn-sm" style={{ color: "var(--accent)", padding: 0, minHeight: 0 }}
                      onClick={() => inputRef.current?.click()}>
                browse your computer
              </button>
            </span>
            <span className="hint">Headings, bold and italic words, tables, headers and footers are kept.</span>
          </>
        )}
      </div>

      <input ref={inputRef} type="file" accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
             className="sr-only" tabIndex={-1} aria-label="Upload a .docx file"
             onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
      {renderDialog()}
    </div>
  );

  function renderDialog() {
    return (
      <dialog ref={dialogRef} className="dialog" aria-labelledby="dlg-title" onClose={() => !loading && setFile(null)}>
        <div className="dialog-head">
          <h2 id="dlg-title">{file?.name}</h2>
          <button type="button" className="btn btn-sm" aria-label="Close" onClick={() => setFile(null)}>
            <X size={16} aria-hidden />
          </button>
        </div>
        <p className="hint" style={{ fontSize: 14, marginBottom: 20 }}>
          {file ? formatSize(file.size) : ""} · Short lines and headings are kept as-is.
        </p>
        <label className="label" htmlFor="doc-strength">Strength</label>
        <input id="doc-strength" type="range" className="range" min={10} max={100} step={5} value={intensity}
               style={{ "--pct": pct } as React.CSSProperties} onChange={(e) => setIntensity(Number(e.target.value))}
               aria-valuetext={`${intensity} of 100`} />
        <div className="range-labels"><span>Light touch</span><span>Full rewrite</span></div>
        <div style={{ marginTop: 16 }}>
          <AdvancedSettings {...advanced} />
        </div>
        <div className="dialog-actions">
          <button type="button" className="btn" onClick={() => setFile(null)}>Cancel</button>
          <button type="button" className="btn btn-primary" onClick={start} autoFocus>Start</button>
        </div>
      </dialog>
    );
  }
}
