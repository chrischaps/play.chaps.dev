import { defineConfig } from 'astro/config';
import tailwind from '@astrojs/tailwind';

export default defineConfig({
  site: 'https://play.chaps.dev',
  integrations: [tailwind()],
  build: {
    // No /_astro/ files: the page's CSS is in the page and its scripts are
    // inline, so the site works from any path (the github.io address
    // before the custom domain, a folder on a local server).
    inlineStylesheets: 'always',
  },
});
