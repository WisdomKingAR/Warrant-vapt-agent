"use client";
import React, { useState } from "react";
import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";
import { useApprovalToken } from "./ApprovalContext";

export function TokenEntry({ rejected }: { rejected: boolean }) {
  const { setToken } = useApprovalToken();
  const [value, setValue] = useState("");
  return (
    <form className="doc"
      onSubmit={e => { e.preventDefault(); if (value.trim()) setToken(value.trim()); }}>
      <h2>Permission needed</h2>
      <div className="doc-body">
      <p>Only a person can approve this step. Enter the human token to prove it is you. It is printed in the window where you ran start.ps1.</p>
      <Input label="Human token" type="password" value={value} onChange={setValue} placeholder="Paste the token here"
        errorText={rejected ? "That token did not work. It changes every time the backend restarts. Copy the newest one and try again." : undefined} />
      <Button type="submit" variant="primary" disabled={!value.trim()}>Use this token</Button>
      </div>
    </form>
  );
}
