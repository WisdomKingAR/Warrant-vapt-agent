// Warrant shared Table component — real <table>, tokens only
import React from "react";

interface Column {
  key: string;
  label: string;
}

interface TableProps {
  columns: Column[];
  rows: Record<string, unknown>[];
  onRowClick?: (row: Record<string, unknown>) => void;
  emptyMessage?: string;
}

export function Table({
  columns,
  rows,
  onRowClick,
  emptyMessage = "No data.",
}: TableProps) {
  const tableStyle: React.CSSProperties = {
    width: "100%",
    borderCollapse: "collapse",
    fontFamily: "var(--font-sans)",
    fontSize: "var(--font-size-base)",
    color: "var(--color-text)",
  };

  const thStyle: React.CSSProperties = {
    textAlign: "left",
    padding: "var(--space-2) var(--space-3)",
    borderBottom: "2px solid var(--color-border)",
    fontSize: "var(--font-size-sm)",
    fontWeight: 600,
    color: "var(--color-text-muted)",
    background: "var(--color-surface)",
    whiteSpace: "nowrap",
  };

  const tdStyle: React.CSSProperties = {
    padding: "var(--space-2) var(--space-3)",
    borderBottom: "var(--border-width) solid var(--color-border)",
    verticalAlign: "top",
  };

  if (rows.length === 0) {
    return (
      <div
        style={{
          padding: "var(--space-6)",
          textAlign: "center",
          color: "var(--color-text-muted)",
          fontSize: "var(--font-size-base)",
        }}
      >
        {emptyMessage}
      </div>
    );
  }

  return (
    <table style={tableStyle}>
      <thead>
        <tr>
          {columns.map((col) => (
            <th key={col.key} scope="col" style={thStyle}>
              {col.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, rowIdx) => (
          <tr
            key={rowIdx}
            onClick={onRowClick ? () => onRowClick(row) : undefined}
            style={{
              cursor: onRowClick ? "pointer" : "default",
            }}
            onMouseEnter={(e) => {
              if (onRowClick) {
                (e.currentTarget as HTMLTableRowElement).style.background =
                  "var(--color-surface)";
              }
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLTableRowElement).style.background = "";
            }}
          >
            {columns.map((col) => (
              <td key={col.key} style={tdStyle}>
                {String(row[col.key] ?? "")}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
