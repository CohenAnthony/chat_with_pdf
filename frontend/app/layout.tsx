import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Chat avec vos PDF",
  description: "Importez des PDF et discutez avec eux, réponses sourcées.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
