"use client";
import { ApprovalsPage } from "@/features/approvals";
import { ApprovalProvider } from "@/features/approvals";
export default function Page() {
  return <ApprovalProvider><ApprovalsPage /></ApprovalProvider>;
}

