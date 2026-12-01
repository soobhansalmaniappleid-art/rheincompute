import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { GpuClasses } from "@/components/gpu-classes";

function renderWith(body: unknown, status = 200) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify(body), { status })),
  );
  render(
    <AppProviders>
      <GpuClasses />
    </AppProviders>,
  );
}

const row = (name: string) => screen.getByRole("rowheader", { name }).closest("tr")!;

describe("supported GPU classes", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("lists sourced classes without B200 and marks only verified ones as tested", async () => {
    renderWith({ verified: [{ key: "l40s", verified_since: "2026-11" }] });
    expect(await screen.findByText("Tested on our stack · since 2026-11")).toBeInTheDocument();
    expect(within(row("NVIDIA L40S")).getByText(/Tested on our stack/)).toBeInTheDocument();
    for (const name of ["NVIDIA L4", "NVIDIA A100", "NVIDIA H100", "NVIDIA H200"])
      expect(within(row(name)).getByText("Sourced per project")).toBeInTheDocument();
    expect(screen.queryByRole("rowheader", { name: /B200/ })).not.toBeInTheDocument();
  });

  it("claims nothing as tested when evidence is unavailable", async () => {
    renderWith({ detail: "Service could not complete the request" }, 500);
    expect(await screen.findAllByText("Sourced per project")).toHaveLength(5);
    expect(screen.queryByText(/Tested on our stack/)).not.toBeInTheDocument();
  });
});
