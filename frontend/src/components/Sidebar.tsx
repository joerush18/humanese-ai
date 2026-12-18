"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FileText, PenLine } from "lucide-react";

const NAV = [
  { href: "/", label: "Humanizer", icon: PenLine },
  { href: "/documents", label: "Documents", icon: FileText },
];

export default function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="sidebar">
      <Link href="/" className="brand" aria-label="Humanize home">
        <span className="brand-mark" aria-hidden>H</span>
        <span className="brand-name">Humanize</span>
      </Link>
      <nav className="nav" aria-label="Main">
        {NAV.map(({ href, label, icon: Icon }) => (
          <Link key={href} href={href} className="nav-link" aria-current={pathname === href ? "page" : undefined}>
            <Icon size={17} strokeWidth={1.75} aria-hidden />
            {label}
          </Link>
        ))}
      </nav>
      <div className="sidebar-foot">
        <strong>Rule-based engine</strong>
        No AI model. Your text isn&apos;t stored.
      </div>
    </aside>
  );
}
