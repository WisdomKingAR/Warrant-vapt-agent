// Warrant shared Button component — docs/13 design tokens only, no hex values
import React from "react";
import { Spinner } from "./Spinner";

type Variant = "primary" | "secondary" | "danger";
type Size = "md" | "sm";

interface ButtonProps {
  variant: Variant;
  size?: Size;
  loading?: boolean;
  disabled?: boolean;
  onClick?: () => void;
  children: React.ReactNode;
  type?: "button" | "submit";
  style?: React.CSSProperties;
}

const variantStyles: Record<Variant, React.CSSProperties> = {
  primary: {
    background: "var(--color-accent)",
    color: "var(--color-accent-text)",
    borderColor: "var(--color-accent)",
  },
  secondary: {
    background: "transparent",
    color: "var(--color-accent)",
    borderColor: "var(--color-accent)",
  },
  danger: {
    background: "var(--color-bad)",
    color: "var(--color-accent-text)",
    borderColor: "var(--color-bad)",
  },
};

const sizeStyles: Record<Size, React.CSSProperties> = {
  md: { padding: "var(--space-2) var(--space-4)", fontSize: "var(--font-size-base)" },
  sm: { padding: "var(--space-1) var(--space-3)", fontSize: "var(--font-size-sm)" },
};

export function Button({
  variant,
  size = "md",
  loading = false,
  disabled = false,
  onClick,
  children,
  type = "button",
  style,
}: ButtonProps) {
  const isDisabled = disabled || loading;

  const baseStyle: React.CSSProperties = {
    display: "inline-flex",
    alignItems: "center",
    gap: "var(--space-2)",
    border: "var(--border-width) solid",
    borderRadius: "var(--radius)",
    cursor: isDisabled ? "not-allowed" : "pointer",
    opacity: isDisabled ? 0.55 : 1,
    fontFamily: "var(--font-sans)",
    fontWeight: 500,
    lineHeight: 1.4,
    userSelect: "none",
    ...variantStyles[variant],
    ...sizeStyles[size],
    ...style,
  };

  return (
    <button
      type={type}
      style={baseStyle}
      disabled={isDisabled}
      onClick={isDisabled ? undefined : onClick}
      aria-busy={loading}
    >
      {loading && <Spinner />}
      {children}
    </button>
  );
}
