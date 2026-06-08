import type { Metadata } from "next";
import { Inter, Source_Serif_4 } from "next/font/google";

import { Header } from "@/components/header";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const sourceSerif = Source_Serif_4({ subsets: ["latin"], variable: "--font-serif" });

export const metadata: Metadata = {
  title: { default: "ExamVault", template: "%s | ExamVault" },
  description: "A clean archive of BEU question papers, notes, practical files, and syllabus.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${inter.variable} ${sourceSerif.variable} font-[var(--font-inter)]`}>
        <a
          href="#main-content"
          className="fixed left-3 top-3 z-50 -translate-y-20 rounded bg-stone-900 px-3 py-2 text-sm text-white focus:translate-y-0"
        >
          Skip to content
        </a>
        <Header />
        <main id="main-content">{children}</main>
        <footer className="border-t border-stone-200 px-4 py-8 text-center text-xs text-stone-500">
          ExamVault is an independent academic archive for BEU students.
        </footer>
      </body>
    </html>
  );
}
