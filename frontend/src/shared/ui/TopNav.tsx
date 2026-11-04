// Warrant shared TopNav — design tokens only, no hex values
import React from "react";

interface NavLink {
  href: string;
  label: string;
}

interface TopNavProps {
  links?: NavLink[];
  right?: React.ReactNode;
}

export function TopNav({ links = [], right }: TopNavProps) {
  return (
    <nav
      style={{
        display: "flex",
        alignItems: "center",
        gap: "var(--space-5)",
        padding: "0 var(--space-5)",
        height: "48px",
        borderBottom: "1px solid var(--color-border)",
        background: "var(--color-bg)",
        fontFamily: "var(--font-sans)",
        fontSize: "var(--font-size-sm)",
      }}
    >
      <span style={{ fontWeight: 700, color: "var(--color-accent)" }}>Warrant</span>
      {links.map((l) => (
        <a
          key={l.href}
          href={l.href}
          style={{ color: "var(--color-text)", textDecoration: "none" }}
        >
          {l.label}
        </a>
      ))}
      {right && <div style={{ marginLeft: "auto" }}>{right}</div>}
    </nav>
  );
}
