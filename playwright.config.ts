import { defineConfig, devices } from '@playwright/test';
import { defineBddConfig } from 'playwright-bdd';

const testDir = defineBddConfig({
  features: 'clients/shared/e2e/features/**/*.feature',
  steps: [
    'clients/web/vanilla/guide/e2e/steps/**/*.ts',
  ],
});

export default defineConfig({
  testDir,
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',

  use: {
    baseURL: 'http://localhost:8888',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
  ],

  /* Run the RPBot backend before starting the tests.
   * IMPORTANT: Tests run against the REAL LLM server at localhost:1234.
   * No mocks or stubs — E2E tests verify actual end-to-end behavior.
   * Echo mode is only a fallback for environments without LLM access. */
  webServer: {
    command: 'uv run uvicorn rpbot.app:app --host 127.0.0.1 --port 8888',
    url: 'http://localhost:8888/health',
    reuseExistingServer: !process.env.CI,
    timeout: 30000,
    // Pass through RPBOT_ECHO_MODE from environment if set (fallback mode only)
    env: process.env.RPBOT_ECHO_MODE ? { RPBOT_ECHO_MODE: 'true' } : {},
  },
});
