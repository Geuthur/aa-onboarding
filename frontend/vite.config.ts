// Third Party
import react from "@vitejs/plugin-react-swc"
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from "url"
import type { Plugin } from 'vite'
import { defineConfig } from 'vitest/config'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

/*
 * Tesseract.js (screenshot scan of the Goonfleet step) loads its worker, the WebAssembly core and
 * the English language data at runtime. They are shipped with the app instead of a CDN, next to
 * the JS chunks in `react/tesseract/`. Only the LSTM cores are needed; Tesseract.js picks the one
 * the browser supports.
 */
const TESSERACT_FILES: Record<string, string> = {
    "worker.min.js": "node_modules/tesseract.js/dist/worker.min.js",
    "tesseract-core-lstm.wasm.js": "node_modules/tesseract.js-core/tesseract-core-lstm.wasm.js",
    "tesseract-core-simd-lstm.wasm.js": "node_modules/tesseract.js-core/tesseract-core-simd-lstm.wasm.js",
    "tesseract-core-relaxedsimd-lstm.wasm.js": "node_modules/tesseract.js-core/tesseract-core-relaxedsimd-lstm.wasm.js",
    "eng.traineddata.gz": "node_modules/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz",
    "LICENSE": "node_modules/tesseract.js/LICENSE.md",
}

const tesseractAssets = (): Plugin => ({
    name: "tesseract-assets",
    apply: "build",
    generateBundle() {
        for (const [name, source] of Object.entries(TESSERACT_FILES)) {
            this.emitFile({
                type: "asset",
                fileName: `react/tesseract/${name}`,
                source: fs.readFileSync(path.resolve(__dirname, source)),
            });
        }
    },
})

// https://vitejs.dev/config/
export default defineConfig({
    test: {
        environment: 'jsdom',
        setupFiles: ['./src/setupTests.ts'],
    },
    plugins: [react(), tesseractAssets()],
    server: {
        port: 3002,
        proxy: {
            "/api/": {
                target: "http://localhost:8002",
                changeOrigin: true,
                secure: false,
            },
            "/static": {
                target: "http://localhost:8002",
                changeOrigin: true,
                secure: false,
            },
        },
    },
    resolve: {
        alias: {
            '@': path.resolve(__dirname, './src'),
        },
    },
    build: {
        outDir: "build/static/",
        sourcemap: true,
        manifest: true,
        chunkSizeWarningLimit: 1000,
        rollupOptions: {
            output: {
                entryFileNames: "react/js/[name]-[hash].js",
                chunkFileNames: "react/js/[name]-[hash].js",
                assetFileNames: (assetInfo) => {
                    let extType = assetInfo.name?.split(".").at(-1) ?? "bin";
                    if (/png|jpe?g|svg|gif|tiff|bmp|ico/i.test(extType)) {
                        extType = "img";
                    }
                    return `react/${extType}/[name]-[hash][extname]`;
                },
                codeSplitting: {
                    groups: [
                        {
                            name: (id) => {
                                if (
                                    id.includes("react-router-dom") ||
                                    id.includes("react-router") ||
                                    id.includes("react-select") ||
                                    id.includes("react-slider") ||
                                    id.includes("react-query")
                                ) {
                                    return "@react-libs";
                                }
                                if (
                                    id.includes("react-bootstrap") ||
                                    id.includes("bootstrap")
                                ) {
                                    return "@bootstrap-libs";
                                }
                                if (
                                    id.includes("apexcharts") ||
                                    id.includes("react-apexcharts")
                                ) {
                                    return "@chart-libs";
                                }
                                if (
                                    id.includes("i18next") ||
                                    id.includes("i18next-http-backend") ||
                                    id.includes("i18next-browser-languagedetector") ||
                                    id.includes("react-i18next")
                                ) {
                                    return "@lang-libs";
                                }
                                if (id.includes("tesseract.js")) {
                                    return "@ocr-libs";
                                }
                                if (id.includes("node_modules")) {
                                    return "@vendor";
                                }
                            },
                        }
                    ]
                }
            },
        },
    },
})