import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "EKIS — Enterprise Knowledge Intelligence System",
  description: "AI-powered document Q&A with cited answers",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
