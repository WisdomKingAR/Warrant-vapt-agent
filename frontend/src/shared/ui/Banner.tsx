// Warrant shared Banner component — full-width status bar, tokens only
import React from "react";

type BannerVariant = "info" | "held" | "error" | "disconnected";

interface BannerProps {
  variant: BannerVariant;
  message: string;
  action?: React.ReactNode;
}

const ICONS: Record<BannerVariant, string> = {
  info:         "ℹ",
  held:         "⏸",
  error:        "✕",
  disconnected: "⚡",
};

const STYLES: Record<BannerVariant, { bg: string; color: string; border: string }> = {
  info:         { bg: "var(--color-accent-bg)", color: "var(--color-accent)",    border: "var(--color-accent)" },
  held:         { bg: "var(--color-warn-bg)",   color: "var(--color-warn)",      border: "var(--color-warn)" },
  error:        { bg: "var(--color-bad-bg)",    color: "var(--color-bad)",       border: "var(--color-bad)" },
  disconnected: { bg: "var(--color-info-bg)",   color: "var(--color-text-muted)",border: "var(--color-border-strong)" },
};

export function Banner({ variant, message, action }: BannerProps) {
  const { bg, color, border } = STYLES[variant];

  const containerStyle: React.CSSProperties = {
    display: "flex",
    alignItems: "center",
    gap: "var(--space-3)",
    padding: "var(--space-2) var(--space-5)",
    background: bg,
    borderBottom: `var(--border-width) solid ${border}`,
    width: "100%",
    boxSizing: "border-box",
  };

  const iconStyle: React.CSSProperties = {
    color,
    fontWeight: 700,
    fontSize: "var(--font-size-base)",
    flexShrink: 0,
  };

  const textStyle: React.CSSProperties = {
    color: "var(--color-text)",
    fontSize: "var(--font-size-sm)",
    flex: 1,
  };

  return (
    <div role="status" style={containerStyle}>
      <span style={iconStyle} aria-hidden="true">{ICONS[variant]}</span>
      <span style={textStyle}>{message}</span>
      {action && <div style={{ flexShrink: 0 }}>{action}</div>}
    </div>
  );
}
