import { diffWords } from "@/lib/diff";

export default function WordDiff({ before, after }: { before: string; after: string }) {
  return (
    <p className="diff doc-text">
      {diffWords(before, after).map((part, i) =>
        part.kind === "same" ? (
          <span key={i}>{part.text}</span>
        ) : part.kind === "add" ? (
          <ins key={i}>{part.text}</ins>
        ) : (
          <del key={i}>{part.text}</del>
        ),
      )}
    </p>
  );
}
