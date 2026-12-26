import vue from "@vitejs/plugin-vue";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => ({
  plugins: [vue()],
  server: { proxy: { "/api": loadEnv(mode, ".", "API").API_TARGET ?? "http://localhost:8000" } },
}));
