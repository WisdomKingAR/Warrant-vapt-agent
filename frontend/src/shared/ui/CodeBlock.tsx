"use client";
// Warrant shared CodeBlock — design tokens only, no hex values
import React from "react";

interface CodeBlockProps {
  children?: React.ReactNode;
  text?: string;
  label?: string;
  copyable?: boolean;
}

export function CodeBlock({ children, text, label, copyable }: CodeBlockProps) {
  const body = text !== undefined ? text : children;

  return (
    <div>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
          marginBottom: "var(--space-1)",
        }}
      >
        {label && (
          <span
            style={{
              fontSize: "var(--font-size-sm)",
              color: "var(--color-text-muted)",
              fontFamily: "var(--font-sans)",
            }}
          >
            {label}
          </span>
        )}
        {copyable && text !== undefined && (
          <button
            type="button"
            onClick={() => {
              void navigator.clipboard?.writeText(text);
            }}
            style={{
              fontFamily: "var(--font-sans)",
              fontSize: "var(--font-size-sm)",
              color: "var(--color-accent)",
              background: "transparent",
              border: "1px solid var(--color-border)",
              borderRadius: "4px",
              padding: "2px var(--space-2)",
              cursor: "pointer",
            }}
          >
            Copy
          </button>
        )}
      </div>
      <pre
        style={{
          background: "var(--color-surface)",
          border: "1px solid var(--color-border)",
          borderRadius: "4px",
          padding: "var(--space-3) var(--space-4)",
          fontFamily: "var(--font-mono)",
          fontSize: "var(--font-size-sm)",
          overflowX: "auto",
          whiteSpace: "pre-wrap",
          wordBreak: "break-all",
          margin: 0,
          color: "var(--color-text)",
        }}
      >
        {body}
      </pre>
    </div>
  );
}
