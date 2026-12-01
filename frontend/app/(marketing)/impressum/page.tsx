import { notFound } from "next/navigation";
import { Impressum } from "@/components/legal/impressum";
import { legalConfigured } from "@/lib/legal";

export const metadata = { title: "Impressum" };

export default function Page() {
  if (!legalConfigured()) notFound();
  return <Impressum />;
}
