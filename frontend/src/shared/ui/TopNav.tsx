// Warrant shared TopNav — design tokens only, no hex values
"use client";
import React from "react";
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
      <span className="brand">Warrant</span>
      {links.map((l) => (
        <a
          key={l.href}
          href={l.href}
          aria-current={pathname === l.href ? "page" : undefined}
        >
          {l.label}
        </a>
      ))}
      {right && <div style={{ marginLeft: "auto" }}>{right}</div>}
    </nav>
  );
}
