"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Printer } from "lucide-react";
import { InvoiceDocument } from "@/components/invoice-document";
import { useResource } from "@/components/portal-ui";
import { Tr } from "@/components/tr";
import type { Invoice } from "@/lib/types";

export default function Page() {
  const { id } = useParams<{ id: string }>();
  const { data, error } = useResource<Invoice[]>("/customer/billing");
  const invoice = data?.find((item) => item.id === id);
  return (
    <>
      <div className="page-actions no-print" style={{ marginTop: 24 }}>
        <Link href="/dashboard/billing" className="button button-outline">
          <Tr>← Invoices</Tr>
        </Link>
        <button type="button" className="button button-primary" onClick={() => window.print()}>
          <Printer size={16} aria-hidden /> <Tr>Print or save as PDF</Tr>
        </button>
      </div>
      {error && (
        <p className="form-message form-error" role="alert">
          {error}
        </p>
      )}
      {data && !invoice && (
        <p className="form-message">
          <Tr>Invoice not found.</Tr>
        </p>
      )}
      {invoice && <InvoiceDocument invoice={invoice} />}
    </>
  );
}
