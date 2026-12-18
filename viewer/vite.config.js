import { defineConfig } from "vite";
export default defineConfig({
  base: "./",
  publicDir: false,
  build: {
    outDir: "../docs",
    emptyOutDir: false,
    modulePreload: false,
    rollupOptions: {
      output: { entryFileNames: "astra.js", assetFileNames: "astra.[ext]" },
    },
  },
});
