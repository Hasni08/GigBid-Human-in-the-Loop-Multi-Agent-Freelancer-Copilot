import { defineConfig } from '@playwright/test';
import path from 'path';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 60000,
  fullyParallel: false,
  workers: 1,
  use: {
    baseURL: 'http://127.0.0.1:8000',
    trace: 'retain-on-failure',
  },
  webServer: {
    command: 'python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000',
    cwd: path.resolve(here, '../..'),
    url: 'http://127.0.0.1:8000/',
    reuseExistingServer: true,
    timeout: 120000,
  },
});