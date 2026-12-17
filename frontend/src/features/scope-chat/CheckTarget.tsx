"use client";
import React, { useState } from "react";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { Badge } from "@/shared/ui/Badge";
import type { CheckResult } from "./types";

interface CheckTargetProps {
  result: CheckResult | null;
  loading: boolean;
  onCheck: (target: string) => void;
}

export function CheckTarget({ result, loading, onCheck }: CheckTargetProps) {
  const [target, setTarget] = useState("");

  return (
    <div className="form-stack">
      <p>Check whether your saved target list allows an address. Nothing is scanned.</p>
      <div className="toolbar">
        <Input label="Address to check" value={target} onChange={setTarget} placeholder="192.0.2.10" />
        <Button variant="secondary" disabled={!target.trim()} loading={loading} onClick={() => onCheck(target.trim())}>Check</Button>
      </div>
      {result && (
        <div role="status" className="panel data-wrap">
          <p><code>{result.target}</code></p>
          <Badge kind="gate" value={result.decision} /> {result.decisionReason}
          {result.resolvedAddresses?.length ? <p>Resolved: {result.resolvedAddresses.join(", ")}</p> : null}
        </div>
      )}
    </div>
  );
}
