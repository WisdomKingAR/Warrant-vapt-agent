// Warrant shared TopNav — design tokens only, no hex values
"use client";
import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

interface NavLink {
  href: string;
  label: string;
}

interface TopNavProps {
  links?: NavLink[];
  right?: React.ReactNode;
}

export function TopNav({ links = [], right }: TopNavProps) {
  const pathname = usePathname();
  return (
    <nav
      className="top-nav"
      aria-label="Main navigation"
    >
      <Link href="/" className="brand" aria-current={pathname === "/" ? "page" : undefined}>
        Warrant
      </Link>
      {links.map((l) => (
        // Link keeps the app loaded. A plain anchor reloads the page and wipes
        // everything held in memory, including the registered scope.
        <Link
          key={l.href}
          href={l.href}
          aria-current={pathname === l.href ? "page" : undefined}
        >
          {l.label}
        </Link>
      ))}
      {right && <div style={{ marginLeft: "auto" }}>{right}</div>}
    </nav>
  );
}


