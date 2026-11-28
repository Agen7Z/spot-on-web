import { defineConfig, devices } from "@playwright/test";

const testDatabase = process.env.SPOT_ON_TEST_DATABASE_URL;
const frontendPort = process.env.SPOT_ON_BROWSER_TEST_FRONTEND_PORT ?? "4173";
const apiPort = process.env.SPOT_ON_BROWSER_TEST_API_PORT ?? "18001";
const baseURL = `http://127.0.0.1:${frontendPort}`;
const apiTarget = `http://127.0.0.1:${apiPort}`;

export default defineConfig({
  testDir: "./tests",
  retries: process.env.CI ? 1 : 0,
  use: { baseURL, trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],
  webServer: [
    ...(testDatabase ? [{
      command: `uv run --locked uvicorn app.main:app --port ${apiPort} --no-access-log`,
      cwd: "../backend",
      url: `${apiTarget}/api/v1/health/ready`,
      env: { SPOT_ON_DATABASE_URL: testDatabase, SPOT_ON_ENVIRONMENT: "test" },
    }] : []),
    {
      command: `npm run dev -- --port ${frontendPort} --strictPort`,
      url: baseURL,
      env: { SPOT_ON_API_TARGET: apiTarget },
    },
  ],
});
