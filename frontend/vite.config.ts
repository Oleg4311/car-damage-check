import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vite.dev/config/
export default defineConfig({
	plugins: [react()],
	server: {
		// В dev-режиме запросы к API уходят на локальный backend.
		proxy: { "/api": "http://127.0.0.1:8000" },
	},
});
