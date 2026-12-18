import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Vriddhi 2050 — Autonomous Multi-Agent Growth Engine",
  description: "12-agent swarm, MCP tools, Omni-Route dispatcher, and live telemetry",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, background: "#090d16", color: "#e5e7eb", fontFamily: "system-ui, -apple-system, sans-serif" }}>
        {children}
      </body>
    </html>
  );
}
