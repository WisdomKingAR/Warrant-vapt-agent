"use client";
import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

interface Step { href: string; label: string; }

/** The product name, the numbered steps and, at the bottom, whatever the app says is allowed. */
export function SideRail({ steps, footer }: { steps: Step[]; footer?: React.ReactNode }) {
  const pathname = usePathname();
  const current = steps.findIndex(s => s.href === pathname);
  return (
    <header className="rail">
      {/* Link keeps the app loaded. A plain anchor would wipe what is held in memory. */}
      <Link href="/" className="brand" aria-current={pathname === "/" ? "page" : undefined}>Warrant</Link>
      <nav aria-label="Steps">
        {steps.map((s, i) => (
          <Link key={s.href} href={s.href} className={i < current ? "rail-step done" : "rail-step"}
            aria-current={i === current ? "page" : undefined}>
            <b>{i + 1}</b><span>{s.label}</span>
          </Link>
        ))}
      </nav>
      {footer}
    </header>
  );
}
