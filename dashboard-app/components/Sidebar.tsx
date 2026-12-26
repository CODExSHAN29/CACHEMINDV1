"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChartNoAxesCombined, Database, FlaskConical, KeyRound, LayoutDashboard, Receipt } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const items = [
  { label: "Overview", href: "/dashboard", Icon: LayoutDashboard },
  { label: "Analytics", href: "/analytics", Icon: ChartNoAxesCombined },
  { label: "Cache", href: "/cache", Icon: Database },
  { label: "Playground", href: "/playground", Icon: FlaskConical },
  { label: "Keys", href: "/keys", Icon: KeyRound },
  { label: "Billing", href: "/billing", Icon: Receipt },
];

export default function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const path = usePathname();
  const { activeWorkspace } = useAuth();
  return (
    <aside className="console-sidebar">
      <Link href="/" onClick={onNavigate} className="wordmark" aria-label="CacheMind home">
        <span className="brand-mark" aria-hidden="true">C</span><span className="brand-name">CacheMind</span>
      </Link>
      <nav className="console-nav" aria-label="Console navigation">
        {items.map(({ label, href, Icon }) => (
          <Link key={href} href={href} aria-label={label} title={label} onClick={onNavigate} aria-current={path === href ? "page" : undefined}>
            <Icon size={17} aria-hidden="true" /><span className="nav-label">{label}</span>
          </Link>
        ))}
      </nav>
      {activeWorkspace && <div className="sidebar-foot">{activeWorkspace.name}</div>}
    </aside>
  );
}
