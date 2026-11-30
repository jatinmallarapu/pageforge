// Keep document metadata static while the client page manages run state.
import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "PageForge · A page is a hypothesis",
  description: "Browser-grounded generation and repair workbench.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
