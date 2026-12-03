import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, forward /api calls to the Flask app (app.py runs on port 5001).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:5001",
    },
  },
});
