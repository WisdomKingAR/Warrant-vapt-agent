"use client";
import React from "react";
import Link from "next/link";
import { Button } from "@/shared/ui/Button";
import type { ImportResult } from "./api";
import { blockText } from "./words";

export function ImportSummary({ result, onReset }: { result: ImportResult; onReset: () => void }) {
  return (
    <section aria-live="polite" style={{ maxWidth: 680 }}>
      <p>{result.imported.length} of {result.total} findings are inside your target and were added.</p>
      {result.rejected.length > 0 && (
        <div style={{ marginTop: "var(--space-3)" }}>
          <h2>Records left out</h2>
          <ul>{result.rejected.map((item, i) => <li key={`${item.host}-${i}`}><code>{item.host}</code> : {blockText(item.reason)}</li>)}</ul>
        </div>
      )}
      <p style={{ margin: "var(--space-4) 0" }}><Link href="/findings" className="button-link">See findings</Link></p>
      <Button variant="secondary" onClick={onReset}>Import another file</Button>
    </section>
  );
}
