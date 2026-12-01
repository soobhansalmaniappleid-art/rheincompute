import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AppProviders } from "@/components/app-providers";
import { EmailVerification } from "@/components/email-verification";
import ForgotPassword from "@/app/(auth)/forgot-password/page";

const bodies = (fetch: ReturnType<typeof vi.fn>) =>
  fetch.mock.calls.map(([url, options]) => [String(url), JSON.parse(String(options?.body ?? "{}"))]);

describe("email codes", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("confirms the address with the six-digit code", async () => {
    const fetch = vi.fn(async () => new Response(JSON.stringify({ email_verified: true })));
    vi.stubGlobal("fetch", fetch);
    const onVerified = vi.fn();
    render(
      <AppProviders>
        <EmailVerification email="owner@example.org" onVerified={onVerified} />
      </AppProviders>,
    );
    expect(screen.getByText(/owner@example.org/)).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Six-digit code"), "123456");
    await userEvent.click(screen.getByRole("button", { name: "Confirm" }));
    await waitFor(() => expect(onVerified).toHaveBeenCalled());
    expect(bodies(fetch)).toContainEqual(["/api/v1/auth/verify-email", { code: "123456" }]);
  });

  it("resets the password in two steps", async () => {
    const fetch = vi.fn(async () => new Response(JSON.stringify({ queued: true }), { status: 202 }));
    vi.stubGlobal("fetch", fetch);
    render(
      <AppProviders>
        <ForgotPassword />
      </AppProviders>,
    );
    await userEvent.type(screen.getByLabelText("Business email"), "owner@example.org");
    await userEvent.click(screen.getByRole("button", { name: /Send code/ }));
    await userEvent.type(await screen.findByLabelText("Six-digit code"), "654321");
    await userEvent.type(screen.getByLabelText("New password"), "a-brand-new-password-42");
    await userEvent.click(screen.getByRole("button", { name: /Set new password/ }));
    expect(await screen.findByText(/every existing session was signed out/)).toBeInTheDocument();
    expect(bodies(fetch)).toContainEqual([
      "/api/v1/auth/password-reset/confirm",
      { email: "owner@example.org", code: "654321", new_password: "a-brand-new-password-42" },
    ]);
  });
});
