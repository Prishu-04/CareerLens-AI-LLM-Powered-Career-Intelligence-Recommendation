import { defineConfig, devices } from "@playwright/test";
const port = process.env.CAREERLENS_WEB_PORT ?? "3001";
const baseURL = `http://localhost:${port}`;

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  retries: 0,
  reporter: [["list"]],
  outputDir: process.env.PLAYWRIGHT_OUTPUT_DIR ?? "C:/Users/KIIT/AppData/Local/Temp/opencode/careerlens-playwright-results",
  use: { baseURL, trace: "retain-on-failure", screenshot: "only-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `npm run dev -- --port ${port}`,
    url: baseURL,
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
    env: { CAREERLENS_API_INTERNAL_URL: process.env.CAREERLENS_API_INTERNAL_URL ?? "http://127.0.0.1:8000" },
  },
});
