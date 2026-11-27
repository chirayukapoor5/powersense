import { defineConfig } from "@playwright/test";
const executablePath = process.env.BROWSER_EXECUTABLE;
const deployment = process.env.POWERSENSE_URL;
export default defineConfig({
  testDir: "tests",
  testMatch: "*.spec.ts",
  reporter: "list",
  use: {
    baseURL: deployment ?? "http://127.0.0.1:4173/",
    launchOptions: executablePath ? { executablePath } : {},
  },
  webServer: deployment
    ? undefined
    : {
        command: "npm run preview -- --port 4173 --strictPort",
        url: "http://127.0.0.1:4173",
        reuseExistingServer: false,
      },
});
