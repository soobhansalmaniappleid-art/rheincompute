"use client";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useLanguage, t } from "@/lib/i18n";
import type { Usage } from "@/lib/types";

export function UsageChart({ records }: { records: Usage["recent"] }) {
  const { language } = useLanguage();
  if (records.length === 0) return null;
  const grouped = new Map<string, { day: string; input: number; output: number }>();
  for (const record of records) {
    const day = record.created_at.slice(0, 10);
    const value = grouped.get(day) || { day, input: 0, output: 0 };
    value.input += record.prompt_tokens;
    value.output += record.completion_tokens;
    grouped.set(day, value);
  }
  const points = [...grouped.values()].sort((a, b) => a.day.localeCompare(b.day));
  return (
    <section className="panel">
      <h2>{t(language, "Recent synchronized tokens", "Zuletzt synchronisierte Token")}</h2>
      <p>
        {t(
          language,
          "Grouped by UTC day from the latest 100 synchronized requests.",
          "Nach UTC-Tag gruppiert, aus den letzten 100 synchronisierten Anfragen.",
        )}
      </p>
      <div
        className="usage-chart"
        role="img"
        aria-label={t(
          language,
          "Input and output tokens by UTC day",
          "Eingabe- und Ausgabe-Token nach UTC-Tag",
        )}
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={points} accessibilityLayer>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="day" />
            <YAxis allowDecimals={false} />
            <Tooltip />
            <Legend />
            <Bar dataKey="input" name={t(language, "Input tokens", "Eingabe-Token")} fill="#6c2cf7" />
            <Bar dataKey="output" name={t(language, "Output tokens", "Ausgabe-Token")} fill="#8a769f" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
