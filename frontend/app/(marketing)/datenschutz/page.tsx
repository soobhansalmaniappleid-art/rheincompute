import { notFound } from "next/navigation";
import { Datenschutz } from "@/components/legal/datenschutz";
import { legalConfigured } from "@/lib/legal";

export const metadata = { title: "Datenschutzerklärung" };

export default function Page() {
  if (!legalConfigured()) notFound();
  return <Datenschutz />;
}
