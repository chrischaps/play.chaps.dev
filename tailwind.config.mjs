/** @type {import('tailwindcss').Config} */
// chaps.dev's surfaces and type (chrischaps/chaps-dev), with an ember for
// the accent where chaps.dev has blue: flint is what strikes the spark.
export default {
  content: ['./src/**/*.{astro,html,js,ts}'],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: '#0a0a0b',
          raised: '#141416',
          overlay: '#1c1c1f',
        },
        text: {
          primary: '#e8e8e8',
          secondary: '#8f8f8f',
          muted: '#5c5c5c',
        },
        accent: {
          DEFAULT: '#f29a4a',
          hover: '#f7b77a',
          subtle: '#3a2414',
        },
        border: '#2a2a2d',
      },
      fontFamily: {
        sans: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'monospace'],
      },
      fontSize: {
        '2xs': '0.625rem',
      },
      maxWidth: {
        content: '720px',
        wide: '1180px',
      },
    },
  },
  plugins: [],
};
