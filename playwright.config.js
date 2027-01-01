const { defineConfig, devices } = require('@playwright/test');

module.exports = defineConfig({
  testDir: './frontend/tests/e2e',
  // Every test registers its own user, so they can all run at the same time
  fullyParallel: true,
  workers: 4,
  timeout: 20000,
  expect: { timeout: 5000 },
  forbidOnly: !!process.env.CI,
  reporter: 'list',
  use: {
    baseURL: process.env.E2E_BASE_URL || 'http://localhost:8080',
    actionTimeout: 5000,
    trace: 'retain-on-failure'
  },
  projects: [{ name: 'chromium', use: devices['Desktop Chrome'] }]
});
