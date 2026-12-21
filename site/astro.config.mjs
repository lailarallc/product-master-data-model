import { defineConfig } from 'astro/config';
import mermaid from 'astro-mermaid';

export default defineConfig({
  output: 'static',
  // Astro 7's default ('jsx') drops spaces between tags: "sku string PK" became "skustringPK".
  compressHTML: true,
  integrations: [
    mermaid({ autoTheme: false }),
  ],
});
