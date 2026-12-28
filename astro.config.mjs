import { defineConfig } from 'astro/config';

const homologacao = process.env.TREKKO_AMBIENTE === 'homologacao';

export default defineConfig({
  site: 'https://www.trekko.com.br',
  // "preserve" mantém os endereços que já existem: /trilhas e /blog são arquivos
  // (trilhas.html, blog.html) e as demais páginas são pastas com index.html.
  build: { format: 'preserve', assets: 'ativos', inlineStylesheets: 'never' },
  compressHTML: true,
  devToolbar: { enabled: false },
  vite: {
    define: { __HOMOLOGACAO__: JSON.stringify(homologacao) },
    build: { assetsInlineLimit: 0 },
    esbuild: { jsx: 'automatic', jsxImportSource: 'preact' },
  },
});
