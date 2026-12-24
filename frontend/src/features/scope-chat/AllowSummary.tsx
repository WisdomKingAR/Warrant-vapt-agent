import React from "react";
import Link from "next/link";
import { Button } from "@/shared/ui/Button";

interface Props {
  targets: string[];
  exclusions: string[];
  tools: string[];
  loading: boolean;
  saved: boolean;
  onSave: () => void;
}

/** Plain summary of what saving will allow, built from what is typed in the form. */
export function AllowSummary({ targets, exclusions, tools, loading, saved, onSave }: Props) {
  return (
    <aside className="doc" aria-labelledby="allow-heading">
      <h2 id="allow-heading">You are allowing</h2>
      <div className="doc-body">
        <dl className="facts">
          <dt>Scan</dt><dd>{targets.length ? targets.map(t => <p key={t}><code>{t}</code></p>) : "Nothing typed yet"}</dd>
          <dt>With</dt><dd>{tools.join(", ") || "No tool chosen"}</dd>
          <dt>Never</dt><dd>{exclusions.join(", ") || "Nothing listed"}</dd>
          <dt>Attacks</dt><dd>Only after you allow each one</dd>
        </dl>
        <Button variant="primary" loading={loading} disabled={!targets.length || !tools.length} onClick={onSave}>
          Save and continue
        </Button>
        {saved && <p className="small"><Link href="/run">Continue with the saved target</Link></p>}
      </div>
    </aside>
  );
}
