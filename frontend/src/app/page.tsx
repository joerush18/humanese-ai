import Humanizer from "@/components/Humanizer";

export default function HumanizerPage() {
  return (
    <div className="page">
      <header className="page-head">
        <h1>Humanizer</h1>
        <p>Paste a draft, pick a strength, and review every change.</p>
      </header>
      <Humanizer />
    </div>
  );
}
