import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // listen on all interfaces so the Docker port mapping works
    port: 5173,
    watch: { usePolling: true }, // file events don't cross the Windows/Docker bind mount
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
  },
});
