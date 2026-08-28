import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
    plugins: [react()],
    // Component tests run in jsdom. `globals: true` so tests read like the rest
    // of the ecosystem's examples; setupFiles installs jest-dom's matchers and
    // clears the DOM between tests.
    test: {
        environment: 'jsdom',
        globals: true,
        setupFiles: './vitest.setup.js',
        include: ['src/**/*.test.{js,jsx}'],
        css: false,
    },
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
                rewrite: (path) => path.replace(/^\/api/, ''),
            },
        },
    },
});
