import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");

  return {
    plugins: [react()],
    server: {
      host: "127.0.0.1",
      proxy: {
        "/devices": env.NETPULSE_API_TARGET || "http://127.0.0.1:8000",
        "/analytics": env.NETPULSE_API_TARGET || "http://127.0.0.1:8000",
      },
    },
  };
});