import type { Metadata } from "next";
import "@/shared/styles/tokens.css";
import "@/shared/styles/base.css";
import "@/shared/styles/shell.css";
import "@/shared/styles/screens.css";
import { RunProvider } from "./providers";
import { SideRail } from "@/shared/ui/SideRail";
import { WarrantCard } from "@/features/scope-chat";
import { ApprovalProvider } from "@/features/approvals";

export const metadata: Metadata = {
  title: "Warrant",
  description: "AI security scanner that you control. No scan without authority.",
};

const STEPS = [
  { label: "Target", href: "/scope" },
  { label: "Scan", href: "/run" },
  { label: "Findings", href: "/findings" },
  { label: "Report", href: "/report" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body suppressHydrationWarning>
        <RunProvider>
          <ApprovalProvider>
            <div className="app">
              <SideRail steps={STEPS} footer={<WarrantCard />} />
              <main>{children}</main>
            </div>
          </ApprovalProvider>
        </RunProvider>
      </body>
    </html>
  );
}
