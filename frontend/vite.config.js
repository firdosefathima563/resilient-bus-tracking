import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The proxy forwards /api to the Python server. So ONE ngrok tunnel to port 5173
// is enough to test on a phone.
const proxy = { "/api": "http://127.0.0.1:8000" };
const allowedHosts = [".ngrok-free.app", ".ngrok-free.dev", ".ngrok.app", ".trycloudflare.com"];

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy, allowedHosts },
  preview: { port: 4173, proxy, allowedHosts },
});
