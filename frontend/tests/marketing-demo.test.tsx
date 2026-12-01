import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { HowItWorks } from "@/components/marketing/how-it-works";
import { ProductDemo } from "@/components/marketing/product-demo";

const renderWithProviders = (node: React.ReactNode) => render(<AppProviders>{node}</AppProviders>);

describe("marketing demo", () => {
  it("lists the six steps in order", () => {
    renderWithProviders(<HowItWorks />);
    const steps = screen.getAllByRole("listitem");
    expect(steps).toHaveLength(6);
    expect(steps[0]).toHaveTextContent("Create an account");
    expect(steps[5]).toHaveTextContent("Data-processing overview");
  });

  it("is labelled as sample data and walks from a project to its usage, key and data processing", async () => {
    renderWithProviders(<ProductDemo />);
    expect(screen.getByText("DEMO · SAMPLE DATA")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Kanzlei Muster & Partner" }));
    expect(screen.getByRole("tab", { name: "Usage" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Kanzlei Muster & Partner")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("tab", { name: "API key" }));
    await userEvent.click(screen.getByRole("button", { name: "Create demo key" }));
    expect(screen.getByText(/^rc-demo-[0-9a-f]{24}$/)).toBeInTheDocument();
    expect(screen.getByText(/does not work against the API/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("tab", { name: "Data processing" }));
    expect(screen.getByText("RheinCompute · Frankfurt, DE")).toBeInTheDocument();
  });
});
