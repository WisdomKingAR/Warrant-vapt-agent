"use client";
import React, { useState } from "react";
import { errorMessage } from "@/shared/api/client";
import { Banner } from "@/shared/ui/Banner";
import { Button } from "@/shared/ui/Button";
import { suggestScan } from "./api";

/** Fills the form from a sentence. Nothing is saved until the analyst saves it. */
export function DescribeScan({ onSuggest }: { onSuggest: (targets: string[], tools: string[]) => void }) {
  const [sentence, setSentence] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function fill() {
    setBusy(true); setError(null); setNote(null);
    try {
      const found = await suggestScan(sentence.trim());
      if (found.targets.length === 0) setNote("No target found in that sentence. Type the address below.");
      else {
        onSuggest(found.targets, found.tools);
        setNote(`Filled by AI (${found.model}) from your sentence. Check it, then save.`);
      }
    } catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  }

  return (
    <div className="form-stack">
      <label className="field-label" htmlFor="describe-scan">Or describe it in a sentence</label>
      <div className="action-row">
        <input id="describe-scan" className="text-area" maxLength={300} value={sentence}
          onChange={e => setSentence(e.target.value)} placeholder="Check the Juice Shop website"
          onKeyDown={e => { if (e.key === "Enter" && sentence.trim().length > 2) void fill(); }} />
        <Button variant="secondary" loading={busy} disabled={sentence.trim().length < 3} onClick={fill}>Fill the form</Button>
      </div>
      {note && <p className="muted small" role="status">{note}</p>}
      {error && <div role="alert"><Banner variant="error" message={error} /></div>}
    </div>
  );
}
