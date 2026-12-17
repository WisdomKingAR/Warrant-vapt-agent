"use client";
import React from "react";

interface Props { format: string; onFormat: (f: string) => void; onFile: (f: File | null) => void; }

export function ImportFields({ format, onFormat, onFile }: Props) {
  return (
    <>
      <label className="field-label" htmlFor="import-format">Which scanner made the file</label>
      <select id="import-format" className="select-control" value={format} onChange={e => onFormat(e.target.value)}>
        <option value="greenbone">Greenbone or OpenVAS XML</option>
        <option value="nessus">Nessus XML</option>
        <option value="burp">Burp Suite XML</option>
      </select>
      <label className="field-label" htmlFor="import-file">XML file, up to 10 MB</label>
      <input id="import-file" type="file" accept=".xml,text/xml,application/xml" onChange={e => onFile(e.target.files?.[0] ?? null)} />
      <p className="page-note">Results are checked against your target. Anything outside it is left out and listed.</p>
    </>
  );
}
