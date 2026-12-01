import type { Metadata } from "next";
import { LanguageProvider } from "@/lib/i18n";
import { AppProviders } from "@/components/app-providers";
import "@fontsource-variable/space-grotesk";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "RheinCompute | Managed AI Infrastructure", template: "%s | RheinCompute" },
  description:
    "Dedicated GPU infrastructure, model deployment, and managed operations for European AI teams.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <LanguageProvider>
          <AppProviders>{children}</AppProviders>
        </LanguageProvider>
      </body>
    </html>
  );
}
