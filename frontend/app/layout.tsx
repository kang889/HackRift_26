import type { Metadata } from "next";
import {
  Noto_Sans,
  Noto_Sans_Bengali,
  Noto_Sans_SC,
  Noto_Sans_Tamil,
} from "next/font/google";
import "./globals.css";
import { DebugPanel } from "@/components/DebugPanel";

// Latin covers en, ms, tl and id.
const latin = Noto_Sans({ variable: "--font-latin", subsets: ["latin"] });
const sc = Noto_Sans_SC({ variable: "--font-sc", preload: false });
const tamil = Noto_Sans_Tamil({
  variable: "--font-tamil",
  subsets: ["tamil"],
  preload: false,
});
const bengali = Noto_Sans_Bengali({
  variable: "--font-bengali",
  subsets: ["bengali"],
  preload: false,
});
const fonts = [latin, sc, tamil, bengali]
  .map((font) => font.variable)
  .join(" ");

export const metadata: Metadata = {
  title: "Lantern — Patient Interview",
  description: "Multilingual patient history voice interviewer (prototype)",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${fonts} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        {children}
        <DebugPanel />
      </body>
    </html>
  );
}
