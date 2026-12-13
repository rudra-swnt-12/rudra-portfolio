import type { Metadata } from "next";
import localFont from "next/font/local";
import Link from "next/link";
import { Chat } from "@/components/Chat";
import { Nav } from "@/components/Nav";
import { site } from "@/lib/content";
import { SITE_URL } from "@/lib/env";
import { jsonLd } from "@/lib/rudra";
import "./globals.css";

const display = localFont({ src: "../node_modules/@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2", variable: "--font-display", weight: "300 700" });
const body = localFont({ src: "../node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2", variable: "--font-body", weight: "100 900" });
const mono = localFont({ src: "../node_modules/@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2", variable: "--font-code", weight: "100 800", preload: false });

const description = "Rudra Sawant builds AI and backend systems and does graphic design. Project case studies, experience and contact.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "Rudra Sawant, engineering and design", template: "%s | Rudra Sawant" },
  description,
  openGraph: { type: "website", title: "Rudra Sawant, engineering and design", description, siteName: "Rudra Sawant" },
  twitter: { card: "summary_large_image" },
  alternates: { types: { "text/plain": "/llms.txt" } },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable} ${mono.variable}`} data-scroll-behavior="smooth">
      <body>
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify({ ...jsonLd, "@graph": jsonLd["@graph"].filter((n) => n["@type"] === "Person") }).replace(/</g, "\\u003c") }} />
        <a href="#main" className="skip">Skip to content</a>
        <Nav />
        <main id="main">{children}</main>
        <footer className="footer">
          <div className="shell footer-row">
            <span>{site.profile.name}</span>
            <Link href="/#main">Back to top</Link>
          </div>
        </footer>
        <Chat email={site.contact.email} />
      </body>
    </html>
  );
}
