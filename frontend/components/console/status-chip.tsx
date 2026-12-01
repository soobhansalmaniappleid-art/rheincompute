"use client";
import { CheckCircle2, CircleDashed, Loader2, MinusCircle, XCircle } from "lucide-react";
import { useT } from "@/components/tr";

const GOOD = new Set(["running", "active", "succeeded", "published", "resolved", "issued", "enabled"]);
const WORKING = new Set([
  "requested",
  "awaiting_operator",
  "provisioning",
  "terminating",
  "queued",
  "preparing",
  "deploying",
  "health_check",
  "stopping",
]);
const BAD = new Set(["failed", "degraded", "offline", "suspended", "void"]);

/** Status with a console-style icon; the label is translated from the API value. */
export function StatusChip({ value }: { value: string }) {
  const tr = useT();
  const tone = GOOD.has(value) ? "good" : WORKING.has(value) ? "working" : BAD.has(value) ? "bad" : "idle";
  const Icon = {
    good: CheckCircle2,
    working: Loader2,
    bad: XCircle,
    idle: value === "draft" ? CircleDashed : MinusCircle,
  }[tone];
  return (
    <span className={`chip chip-${tone}`}>
      <Icon size={15} aria-hidden className={tone === "working" ? "chip-spin" : undefined} />
      {tr(value.replaceAll("_", " "))}
    </span>
  );
}
