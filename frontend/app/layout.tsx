import "../styles/globals.css";
import type { Metadata } from "next";
import { Sora, IBM_Plex_Sans, IBM_Plex_Serif } from "next/font/google";

const sora = Sora({ subsets: ["latin"], variable: "--font-display" });
const plexSans = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-body",
});
const plexSerif = IBM_Plex_Serif({
  subsets: ["latin"],
  weight: ["400", "600"],
  variable: "--font-serif",
});

export const metadata: Metadata = {
  title: "玄幻长篇创作控制台",
  description: "AI 长篇玄幻小说创作系统控制台",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className={`${sora.variable} ${plexSans.variable} ${plexSerif.variable} bg-atmosphere font-body`}>
        {children}
      </body>
    </html>
  );
}
