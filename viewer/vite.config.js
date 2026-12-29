import { defineConfig } from "vite";
export default defineConfig({
  base: "./",
  publicDir: "demo-assets",
  build: {
    outDir: "dist",
    modulePreload: false,
    rollupOptions: {
      output: { entryFileNames: "astra.js", assetFileNames: "astra.[ext]" },
    },
  },
});
