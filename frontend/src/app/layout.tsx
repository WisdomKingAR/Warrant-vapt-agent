import type { Metadata } from "next";
import "@/shared/styles/tokens.css";
import "@/shared/styles/base.css";
import { RunProvider } from "./providers";
import { TopNav } from "@/shared/ui/TopNav";
import { ApprovalProvider } from "@/features/approvals";

export const metadata: Metadata = {
  title: "Warrant",
  description: "AI security scanner that you control. No scan without authority.",
};

const NAV_LINKS = [
  { label: "1 Target", href: "/scope" },
  { label: "2 Scan", href: "/run" },
  { label: "3 Findings", href: "/findings" },
  { label: "4 Report", href: "/report" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body suppressHydrationWarning>
        <RunProvider>
          <ApprovalProvider>
            <TopNav links={NAV_LINKS} />
            <main style={{ padding: "var(--space-5)" }}>{children}</main>
          </ApprovalProvider>
        </RunProvider>
      </body>
    </html>
  );
}
