import { defineConfig } from '@playwright/test';
const executablePath = process.env.BROWSER_EXECUTABLE;
export default defineConfig({
  testDir: 'tests', testMatch: '*.spec.ts', reporter: 'list',
  use: {baseURL: 'http://127.0.0.1:4173', launchOptions: executablePath ? { executablePath } : {}},
  webServer: {command: 'npm run preview -- --port 4173 --strictPort', url: 'http://127.0.0.1:4173', reuseExistingServer: false}
});
