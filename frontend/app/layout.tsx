import type { Metadata } from "next";
import { Fraunces, Albert_Sans, IBM_Plex_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const display = Fraunces({ subsets: ["latin"], variable: "--font-display", weight: ["600", "700"] });
const body = Albert_Sans({ subsets: ["latin"], variable: "--font-body", weight: ["400", "500", "600"] });
const mono = IBM_Plex_Mono({ subsets: ["latin"], variable: "--font-mono", weight: ["500", "600"] });

export const metadata: Metadata = {
  title: "Musika — agricultural market intelligence",
  description:
    "Price discovery, matching and threat surveillance for Zimbabwe's agricultural markets.",
};

const nav = [
  { href: "/", label: "Dashboard" },
  { href: "/prices", label: "Prices" },
  { href: "/market", label: "Market" },
  { href: "/advisor", label: "Advisor" },
  { href: "/incidents", label: "Alerts" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable} ${mono.variable}`}>
      <head>
        <meta name="darkreader-lock" />
      </head>
      <body>
        <div className="ribbon px-4 py-1.5 text-center">
          Prototype — demonstration data calibrated to published market price ranges
        </div>
        <header className="border-b border-[var(--line)] bg-[var(--paper)]">
          <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
            <Link href="/" className="font-display text-2xl font-bold tracking-tight">
              Musika<span className="gold">.</span>
            </Link>
            <nav className="flex gap-1">
              {nav.map((n) => (
                <Link
                  key={n.href}
                  href={n.href}
                  className="rounded-md px-3 py-1.5 text-sm text-[var(--ink-soft)] hover:bg-[#e7e3d3] hover:text-[var(--ink)]"
                >
                  {n.label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        {children}
        <footer className="mx-auto max-w-5xl px-4 py-8 text-xs text-[var(--ink-soft)]">
          Musika — market infrastructure for Zimbabwe&apos;s agricultural economy.
          Prices are discovered from reports and listings, never set by the platform.
        </footer>
      </body>
    </html>
  );
}
