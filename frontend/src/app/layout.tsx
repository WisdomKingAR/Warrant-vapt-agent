import type { Metadata } from "next";
import "@/shared/styles/tokens.css";
import "@/shared/styles/base.css";
import { RunProvider } from "./providers";
import { TopNav } from "@/shared/ui/TopNav";

export const metadata: Metadata = {
  title: "Warrant",
  description: "Analyst-led AI VAPT agent. No scan without authority.",
};

const NAV_LINKS = [
  { label: "Scope", href: "/scope" },
  { label: "Run", href: "/run" },
  { label: "Findings", href: "/findings" },
  { label: "Approvals", href: "/approvals" },
  { label: "Report", href: "/report" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body suppressHydrationWarning>
        <RunProvider>
          <TopNav links={NAV_LINKS} />
          <main style={{ padding: "var(--space-5)" }}>{children}</main>
        </RunProvider>
      </body>
    </html>
  );
}
