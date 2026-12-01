import { execFileSync } from "node:child_process";
import { expect, request, test } from "@playwright/test";

const BASE = process.env.E2E_BASE_URL!;
const KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPQcHaFvOo2LMPcBFaJKOjZXG4BAjC/74qHEP088U01z e2e@laptop";

function sql(query: string) {
  return execFileSync(
    "docker",
    [
      "exec",
      process.env.RHEINCOMPUTE_CHECK_CONTAINER!,
      "psql",
      "-U",
      "postgres",
      "-d",
      "rheincompute_test",
      "-tAc",
      query,
    ],
    { encoding: "utf8" },
  ).trim();
}

/** Runs one worker step, as the background worker would. */
function workerStep(step: "route_requests") {
  const backend = process.env.BACKEND_DIR!;
  execFileSync(
    `${backend}/.venv/bin/python`,
    [
      "-c",
      `from app.core.database import SessionLocal\nfrom app.compute.instances import ${step}\nwith SessionLocal() as db: ${step}(db)`,
    ],
    { cwd: backend, env: process.env },
  );
}

test("a new customer buys, connects to and terminates a GPU instance", async ({ page }) => {
  const email = `e2e-${Date.now()}@example.org`;
  const admin = await request.newContext({ baseURL: BASE, extraHTTPHeaders: { origin: BASE } });
  expect(
    (
      await admin.post("/api/v1/auth/login", {
        data: { email: process.env.ADMIN_EMAIL, password: process.env.ADMIN_PASSWORD },
      })
    ).ok(),
  ).toBe(true);

  // Sign up and confirm the email with the code from the outbox.
  await page.goto("/register");
  await page.getByLabel("Full name").fill("E2E Customer");
  await page.getByLabel("Company name").fill("E2E GmbH");
  await page.getByLabel("Country code (ISO 3166-1)").fill("DE");
  await page.getByLabel("Business email").fill(email);
  await page.getByLabel("Password").fill("e2e-customer-password-42");
  await page.getByRole("button", { name: /Create account/ }).click();
  await page.waitForURL("**/dashboard");
  const body = sql(
    `select body from email_outbox where recipient = '${email}' order by created_at desc limit 1`,
  );
  await page.getByLabel("Six-digit code").fill(body.match(/\b(\d{6})\b/)![1]);
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByText(/Confirm your email address/)).toHaveCount(0);

  // The operator publishes an offer, enables the organization and books a bank transfer.
  const me = await (await page.request.get("/api/v1/auth/me")).json();
  const organizationId = me.organizations[0].id;
  const provider = await (
    await admin.post("/api/v1/admin/providers", {
      data: { name: `E2E Cloud ${Date.now()}`, region: "FR", regions: ["fr-par-2"] },
    })
  ).json();
  const offer = await (
    await admin.post(`/api/v1/admin/providers/${provider.id}/offers`, {
      data: {
        name: "L4 1x",
        region: "fr-par-2",
        gpu_model: "NVIDIA L4",
        gpu_count: 1,
        vram_gb: 24,
        cpu_cores: 8,
        ram_gb: 48,
        storage_gb: 100,
        hourly_cost_eur: "1.00",
        source_reference: "https://example.org/pricing",
      },
    })
  ).json();
  for (const [path, data] of [
    [`/api/v1/admin/offers/${offer.id}/publication`, { self_service: true, customer_hourly_eur: "1.5000" }],
    [`/api/v1/admin/organizations/${organizationId}/compute`, { enabled: true }],
  ] as const)
    expect((await admin.patch(path, { data })).ok()).toBe(true);
  expect(
    (
      await admin.post(`/api/v1/admin/organizations/${organizationId}/credits`, {
        data: { kind: "topup", amount_eur: "20.00", description: "Bank transfer", reference: "E2E-1" },
      })
    ).ok(),
  ).toBe(true);

  // The customer adds a key and orders through the create flow.
  await page.goto("/dashboard/compute/ssh-keys");
  await page.getByLabel("Key name").fill("laptop");
  await page.getByLabel("Public key").fill(KEY);
  await page.getByRole("button", { name: /Add key/ }).click();
  await expect(page.getByRole("cell", { name: "laptop" })).toBeVisible();
  await page.goto("/dashboard/compute/new");
  await expect(page.getByText("€1,095.00").or(page.getByText("€1095.00"))).toBeVisible();
  await page.getByLabel("Instance name").fill("e2e-gpu");
  await page.getByRole("button", { name: /Create instance/ }).click();
  await page.waitForURL("**/dashboard/compute");
  await expect(page.getByRole("cell", { name: /e2e-gpu/ })).toBeVisible();

  // The worker queues it; the operator installs the snapshotted key and marks it running.
  workerStep("route_requests");
  const queue = await (await admin.get("/api/v1/admin/compute/instances?status=awaiting_operator")).json();
  const ordered = queue.find((item: { name: string }) => item.name === "e2e-gpu");
  expect(ordered.authorized_keys).toContain(KEY.split(" ")[1]);
  expect(
    (
      await admin.post(`/api/v1/admin/compute/instances/${ordered.id}/fulfill`, {
        data: { provider_server_id: "srv-e2e", public_address: "203.0.113.50", ssh_user: "root" },
      })
    ).ok(),
  ).toBe(true);
  await page.reload();
  await expect(page.getByText("ssh root@203.0.113.50")).toBeVisible();

  // The detail page shows the connection details and lets the customer ask for a snapshot.
  await page.getByRole("link", { name: "e2e-gpu" }).click();
  await page.getByRole("tab", { name: "Network" }).click();
  await expect(page.getByText("203.0.113.50").first()).toBeVisible();
  await page.getByRole("tab", { name: "Stats" }).click();
  await expect(page.getByText(/Hardware statistics are not connected yet/)).toBeVisible();
  await page.getByRole("tab", { name: "Snapshots" }).click();
  await page.getByLabel("Snapshot name").fill("before-upgrade");
  await page.getByRole("button", { name: /Request snapshot/ }).click();
  await expect(page.getByRole("cell", { name: "before-upgrade" })).toBeVisible();
  await page.getByRole("tab", { name: "Activity" }).click();
  await expect(page.getByText("Snapshot before-upgrade requested")).toBeVisible();
  await page.goto("/dashboard/compute");

  // Terminating needs confirmation and stops billing.
  await page.getByRole("button", { name: "Terminate" }).click();
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByText("terminating")).toBeVisible();
  await admin.dispose();
});
