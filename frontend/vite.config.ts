import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "127.0.0.1",
    proxy: {
      "/api": { target: process.env.SPOT_ON_API_TARGET ?? "http://127.0.0.1:18000" },
    },
  },
  test: { include: ["src/**/*.test.ts"] },
});
