import { defineConfig, devices } from "@playwright/test";

// Run through `python3 scripts/check-e2e.py`, which starts the real stack and sets E2E_BASE_URL.
export default defineConfig({
  testDir: "e2e",
  timeout: 90_000,
  retries: 0,
  reporter: "list",
  use: { baseURL: process.env.E2E_BASE_URL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
