import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Job Hunter Agent for Divina Luyeye",
  description:
    "Collecte intelligente 09h00 & 18h00 (France Travail OAuth2 + Extension Chrome MV3), scoring Gemini 2.5 Flash, et candidatures Gmail sous validation humaine.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" className="dark">
      <body className="antialiased selection:bg-emerald-500/30 selection:text-emerald-100">
        {children}
      </body>
    </html>
  );
}
