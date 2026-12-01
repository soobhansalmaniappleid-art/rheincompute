"use client";
import { Tr, useT } from "@/components/tr";
import { useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from "recharts";
import { useResource } from "@/components/portal-ui";
type GpuReading = {
  index: number;
  name: string;
  utilization_pct: number | null;
  memory_used_mib: number | null;
  memory_total_mib: number | null;
  temperature_c: number | null;
  power_w: number | null;
};
export function NodeMetrics({ base }: { base: string }) {
  const tr = useT();
  const [hours, setHours] = useState("24");
  const resource = useResource<{
    hours: number;
    limit: number;
    truncated: boolean;
    source: string;
    samples: {
      observed_at: string;
      metrics: {
        cpu_pct: number | null;
        ram_pct: number | null;
        disk_pct: number | null;
        gpus?: GpuReading[];
      };
    }[];
  }>(`${base}/metrics?hours=${hours}`);
  return (
    <section className="panel">
      <label htmlFor="metric_period">
        <Tr>Measurement window</Tr>{" "}
      </label>
      <select id="metric_period" value={hours} onChange={(event) => setHours(event.target.value)}>
        {[1, 6, 24, 168].map((value) => (
          <option key={value} value={value}>
            <Tr>Last</Tr> {value} hours
          </option>
        ))}
      </select>
      {resource.error && (
        <p role="alert" className="form-message form-error">
          {resource.error}
        </p>
      )}
      {resource.loading && (
        <p role="status">
          <Tr>Loading measurements…</Tr>
        </p>
      )}
      {resource.data?.samples.length === 0 && (
        <p>
          <Tr>No measurements available for this window. Missing data is not zero usage.</Tr>
        </p>
      )}
      {!!resource.data?.samples.length && (
        <>
          <p>
            <Tr>Source:</Tr> {resource.data.source} · {resource.data.samples.length} <Tr>samples ·</Tr>{" "}
            {resource.data.truncated ? (
              tr("Latest {count} samples only; the full window is not represented.", {
                count: resource.data.limit,
              })
            ) : (
              <Tr>{"All available samples in the selected window."}</Tr>
            )}
          </p>
          <p>
            <Tr>Observed</Tr> {new Date(resource.data.samples[0].observed_at).toLocaleString()} →{" "}
            {new Date(resource.data.samples[resource.data.samples.length - 1].observed_at).toLocaleString()}.{" "}
            {Date.now() - Date.parse(resource.data.samples[resource.data.samples.length - 1].observed_at) >
            180000 ? (
              <Tr>{"Latest reading is stale."}</Tr>
            ) : (
              <Tr>{"Latest reading is recent."}</Tr>
            )}
          </p>
          <h3>
            <Tr>GPU sensors · latest observed sample</Tr>
          </h3>
          {(resource.data.samples[resource.data.samples.length - 1].metrics.gpus || []).length === 0 ? (
            <p>
              <Tr>GPU sensor readings are unavailable.</Tr>
            </p>
          ) : (
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr>
                    <th>
                      <Tr>GPU</Tr>
                    </th>
                    <th>
                      <Tr>Utilization %</Tr>
                    </th>
                    <th>
                      <Tr>VRAM used / total MiB</Tr>
                    </th>
                    <th>
                      <Tr>Temperature °C</Tr>
                    </th>
                    <th>
                      <Tr>Power W</Tr>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {resource.data.samples[resource.data.samples.length - 1].metrics.gpus?.map((gpu) => (
                    <tr key={gpu.index}>
                      <td>
                        {gpu.index}: {gpu.name}
                      </td>
                      <td>{gpu.utilization_pct ?? "—"}</td>
                      <td>
                        {gpu.memory_used_mib ?? "—"} / {gpu.memory_total_mib ?? "—"}
                      </td>
                      <td>{gpu.temperature_c ?? "—"}</td>
                      <td>{gpu.power_w ?? "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <h3>
            <Tr>Host resource history · measured percent</Tr>
          </h3>
          <div style={{ height: 280, minWidth: 0 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={resource.data.samples.map((item) => ({
                  time: new Date(item.observed_at).toLocaleString(),
                  ...item.metrics,
                }))}
              >
                <XAxis dataKey="time" hide />
                <YAxis domain={[0, 100]} unit="%" />
                <Tooltip />
                <Legend />
                <Line dataKey="cpu_pct" name="CPU %" stroke="#7428fa" dot={false} connectNulls={false} />
                <Line dataKey="ram_pct" name="RAM %" stroke="#198b78" dot={false} connectNulls={false} />
                <Line dataKey="disk_pct" name="Disk %" stroke="#a25f16" dot={false} connectNulls={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </section>
  );
}
