// Warrant shared EmptyState — design tokens only, no hex values
import React from "react";

interface EmptyStateProps {
  message: string;
  detail?: string;
}

export function EmptyState({ message, detail }: EmptyStateProps) {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: "var(--space-7)",
        color: "var(--color-text-muted)",
        fontFamily: "var(--font-sans)",
        textAlign: "center",
      }}
    >
      <div style={{ fontSize: "var(--font-size-lg)", marginBottom: "var(--space-2)" }}>
        {message}
      </div>
      {detail && (
        <div style={{ fontSize: "var(--font-size-sm)" }}>{detail}</div>
      )}
    </div>
  );
}
