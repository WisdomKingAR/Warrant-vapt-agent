// Warrant shared Input component — tokens only, no hex values
import React from "react";

interface InputProps {
  label: string;
  value: string;
  onChange: (v: string) => void;
  helperText?: string;
  errorText?: string;
  required?: boolean;
  disabled?: boolean;
  type?: string;
  placeholder?: string;
}

export function Input({
  label,
  value,
  onChange,
  helperText,
  errorText,
  required = false,
  disabled = false,
  type = "text",
  placeholder,
}: InputProps) {
  const hasError = Boolean(errorText);
  const inputId = `input-${label.toLowerCase().replace(/\s+/g, "-")}`;

  const inputStyle: React.CSSProperties = {
    display: "block",
    width: "100%",
    padding: "var(--space-2) var(--space-3)",
    fontFamily: "var(--font-sans)",
    fontSize: "var(--font-size-base)",
    color: "var(--color-text)",
    background: disabled ? "var(--color-surface)" : "var(--color-bg)",
    border: `var(--border-width) solid ${hasError ? "var(--color-bad)" : "var(--color-border)"}`,
    borderRadius: "var(--radius)",
    outline: "none",
    cursor: disabled ? "not-allowed" : "text",
    opacity: disabled ? 0.65 : 1,
    boxSizing: "border-box",
  };

  const labelStyle: React.CSSProperties = {
    display: "block",
    fontSize: "var(--font-size-sm)",
    fontWeight: 500,
    color: "var(--color-text)",
    marginBottom: "var(--space-1)",
  };

  const helperStyle: React.CSSProperties = {
    marginTop: "var(--space-1)",
    fontSize: "var(--font-size-sm)",
    color: hasError ? "var(--color-bad)" : "var(--color-text-muted)",
  };

  return (
    <div style={{ display: "flex", flexDirection: "column" }}>
      <label htmlFor={inputId} style={labelStyle}>
        {label}
        {required && (
          <span
            aria-hidden="true"
            style={{ color: "var(--color-bad)", marginLeft: "var(--space-1)" }}
          >
            *
          </span>
        )}
      </label>
      <input
        id={inputId}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        required={required}
        placeholder={placeholder}
        style={inputStyle}
        aria-invalid={hasError}
        aria-describedby={
          helperText || errorText ? `${inputId}-helper` : undefined
        }
      />
      {(helperText || errorText) && (
        <span id={`${inputId}-helper`} role={hasError ? "alert" : undefined} style={helperStyle}>
          {errorText ?? helperText}
        </span>
      )}
    </div>
  );
}
