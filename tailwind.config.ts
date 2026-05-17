import type { Config } from 'tailwindcss';

export default {
  content: [
    './clients/web/vanilla/guide/**/*.{html,ts,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        // Match the vanilla app's dark theme
        'rpbot-bg-primary': '#1a1a2e',
        'rpbot-bg-secondary': '#16213e',
        'rpbot-bg-sidebar': '#0f1626',
        'rpbot-bg-input': '#1e2a45',
        'rpbot-bg-hover': '#243b5a',
        'rpbot-bg-active': '#1b4965',
        'rpbot-text-primary': '#e0e0e0',
        'rpbot-text-secondary': '#8a8fa8',
        'rpbot-text-muted': '#5a5f78',
        'rpbot-accent': '#4fc3f7',
        'rpbot-accent-dim': '#2980b9',
        'rpbot-border': '#2a3050',
        'rpbot-danger': '#e74c3c',
      },
      fontFamily: {
        sans: [
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'Roboto',
          '"Helvetica Neue"',
          'sans-serif',
        ],
        mono: ['"SF Mono"', '"Fira Code"', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
} satisfies Config;
