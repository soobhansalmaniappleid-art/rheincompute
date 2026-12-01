import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { GpuPricing } from "@/components/gpu-pricing";

const mount = (body: unknown) => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify(body))),
  );
  render(
    <AppProviders>
      <GpuPricing />
    </AppProviders>,
  );
};

describe("public GPU pricing", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("itemizes provider cost, our fee and the price", async () => {
    mount([
      {
        gpu: "1× NVIDIA L4",
        vram_gb: 24,
        region: "fr-par-2",
        provider_cost_eur_hour: "1.00",
        rheincompute_fee_eur_hour: "0.3000",
        price_eur_hour: "1.3000",
      },
    ]);
    expect(await screen.findByText(/1× NVIDIA L4 · 24 GB/)).toBeInTheDocument();
    expect(screen.getByText("€1.00")).toBeInTheDocument();
    expect(screen.getByText("€0.30")).toBeInTheDocument();
    expect(screen.getByText("€1.30")).toBeInTheDocument();
  });

  it("invents no prices when nothing is published", async () => {
    mount([]);
    expect(await screen.findByText(/No GPU prices are published yet/)).toBeInTheDocument();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});
