import { defineConfig } from "@playwright/test";
import path from "node:path";

const fakeCam = path.resolve(__dirname, "e2e/empty-room.y4m");
const repo = path.resolve(__dirname, "..");

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  use: {
    baseURL: "http://localhost:3000",
    channel: process.env.PW_CHANNEL || undefined, // "chrome" to use an installed Google Chrome
    permissions: ["camera"],
    launchOptions: {
      args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-video-capture=${fakeCam}`],
    },
  },
  webServer: [
    {
      command: "rm -rf e2e.db .e2e-storage && python -m uvicorn app.main:create_app --factory --port 8000",
      cwd: path.join(repo, "backend"),
      url: "http://localhost:8000/healthz",
      env: {
        FITOVA_ENV: "development", FITOVA_DEV_SEED: "1", FITOVA_CORS_ORIGINS: "http://localhost:3000",
        DATABASE_URL: "sqlite:///./e2e.db", FITOVA_STORAGE_DIR: "./.e2e-storage",
      },
      reuseExistingServer: !process.env.CI,
    },
    {
      command: "npx next start -p 3000",
      url: "http://localhost:3000",
      env: { NEXT_PUBLIC_FITOVA_API_URL: "http://localhost:8000" },
      reuseExistingServer: !process.env.CI,
    },
  ],
});
