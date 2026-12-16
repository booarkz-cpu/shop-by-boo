import {defineConfig} from '@playwright/test';
import path from 'node:path';
import {miniAppKey, miniAppOrigin} from './e2e/miniapp-launch';

const python = process.env.PASSKEY_TEST_PYTHON || 'python';
const cwd = path.resolve(__dirname, '../../..');
const env = {
  APP_ENV: 'test', APP_SECRET: 'browser-test-only-secret-at-least-32-characters',
  COOKIE_SECURE: 'false', COOKIE_SAMESITE: 'lax', MOBILE_REQUIRE_PROOF: 'false',
};
export default defineConfig({
  testDir:'./e2e',workers:1,timeout:30000,
  use:{baseURL:'http://localhost:8777',browserName:'chromium',headless:true,launchOptions:process.env.E2E_CHROMIUM_PATH?{executablePath:process.env.E2E_CHROMIUM_PATH}:{}},
  webServer: [
    {
      command: `${python} tests/passkey_browser_server.py`, cwd, url: 'http://localhost:8777', reuseExistingServer: false,
      env: {...env, CUSTOMER_WEBAUTHN_ORIGIN: 'http://localhost:8777', WEBAUTHN_ORIGIN: 'http://localhost:8777',
        GOOGLE_CLIENT_ID: 'e2e-google-client', GOOGLE_CLIENT_SECRET: 'e2e-google-secret', GOOGLE_REDIRECT_URI: 'https://shop.example.test/api/auth/google/callback'},
    },
    // The admin suite requires an unconfigured bot. Isolate Mini App sessions and data.
    {
      command: `${python} -m uvicorn passkey_browser_server:app --app-dir tests --host 127.0.0.1 --port 8778 --log-level warning`,
      cwd, url: miniAppOrigin + '/cabinet/', reuseExistingServer: false,
      env: {...env, BOT_TOKEN: miniAppKey, BROWSER_RESTRICTED_TELEGRAM_ID: '71010', BROWSER_DATABASE_URL: '', BROWSER_REDIS_URL: ''},
    },
  ],
});
