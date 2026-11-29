import type { Metadata, Viewport } from "next";
import { Manrope, Sora } from "next/font/google";
import "./globals.css";
import { SiteFooter, SiteHeader } from "@/components/chrome";

const sora = Sora({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-sora" });
const manrope = Manrope({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-manrope" });

export const metadata: Metadata = {
  metadataBase: new URL("https://fitovaai.com"),
  title: { default: "FITOVA AI · Perfect Fit. Anywhere.", template: "%s · FITOVA AI" },
  description: "Remote body measurement for bespoke tailoring. A guided phone video, fully clothed, reviewed by your tailor.",
  manifest: "/manifest.webmanifest",
  icons: { icon: "/icons/icon.svg", apple: "/icons/icon-192.png" },
  openGraph: { siteName: "FITOVA AI", url: "https://fitovaai.com", type: "website" },
};

export const viewport: Viewport = { themeColor: "#0A1423", width: "device-width", initialScale: 1 };

// Applies the saved/system theme before paint to avoid a flash.
const themeScript = `(()=>{try{const t=localStorage.getItem('fitova-theme');const d=t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;document.documentElement.classList.toggle('dark',d)}catch(e){}})()`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${sora.variable} ${manrope.variable}`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="flex min-h-dvh flex-col">
        <SiteHeader />
        <main className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
