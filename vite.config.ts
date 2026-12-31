import {defineConfig} from 'vite';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
    server: {
        watch: {
            usePolling: true, // forces Hot Module Replacement
            ignored:['**/.venv/**', '**/data/raw/**']
        }
    },

    plugins: [
        tailwindcss(),
    ]
})