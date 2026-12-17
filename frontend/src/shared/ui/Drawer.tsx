"use client";

import React, { useEffect, useEffectEvent, useRef } from "react";

interface DrawerProps {
  open: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
}

export function Drawer({ open, onClose, title, children }: DrawerProps) {
  const drawerRef = useRef<HTMLDivElement>(null);
  // Parents pass a new onClose on every render; that must not move the focus again.
  const close = useEffectEvent(() => onClose());

  useEffect(() => {
    if (!open || !drawerRef.current) return;
    const previousFocus = document.activeElement;
    const focusable = () => drawerRef.current?.querySelectorAll<HTMLElement>(
      'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    );
    focusable()?.[0]?.focus();
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape") { close(); return; }
      if (e.key !== "Tab") return;
      const items = focusable();
      if (!items?.length) { e.preventDefault(); return; }
      if (e.shiftKey && document.activeElement === items[0]) {
        e.preventDefault(); items[items.length - 1].focus();
      } else if (!e.shiftKey && document.activeElement === items[items.length - 1]) {
        e.preventDefault(); items[0].focus();
      }
    };
    document.addEventListener("keydown", handler);
    return () => {
      document.removeEventListener("keydown", handler);
      if (previousFocus instanceof HTMLElement) previousFocus.focus();
    };
  }, [open]);

  if (!open) return null;

  const scrimStyle: React.CSSProperties = {
    position: "fixed",
    inset: 0,
    background: "var(--color-scrim)",
    zIndex: 100,
  };

  const panelStyle: React.CSSProperties = {
    position: "fixed",
    top: 0,
    right: 0,
    bottom: 0,
    width: 480,
    maxWidth: "100vw",
    background: "var(--color-bg)",
    borderLeft: "var(--border-width) solid var(--color-border)",
    zIndex: 101,
    display: "flex",
    flexDirection: "column",
    overflowY: "auto",
  };

  const headerStyle: React.CSSProperties = {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "var(--space-4) var(--space-5)",
    borderBottom: "var(--border-width) solid var(--color-border)",
    flexShrink: 0,
  };

  const titleStyle: React.CSSProperties = {
    fontSize: "var(--font-size-lg)",
    fontWeight: 600,
    color: "var(--color-text)",
  };

  const closeStyle: React.CSSProperties = {
    background: "transparent",
    border: "none",
    cursor: "pointer",
    color: "var(--color-text-muted)",
    fontSize: "var(--font-size-lg)",
    lineHeight: 1,
    padding: "var(--space-1)",
    borderRadius: "var(--radius)",
  };

  const bodyStyle: React.CSSProperties = {
    padding: "var(--space-5)",
    flex: 1,
    overflowY: "auto",
  };

  return (
    <>
      <div style={scrimStyle} aria-hidden="true" onClick={onClose} />
      <div
        ref={drawerRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-title"
        style={panelStyle}
      >
        <div style={headerStyle}>
          <span id="drawer-title" style={titleStyle}>
            {title}
          </span>
          <button type="button" style={closeStyle} onClick={onClose} aria-label="Close drawer">
            ✕
          </button>
        </div>
        <div style={bodyStyle}>{children}</div>
      </div>
    </>
  );
}
