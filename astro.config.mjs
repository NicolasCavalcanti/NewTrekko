import fs from 'node:fs';
import { defineConfig } from 'astro/config';

const homologacao = process.env.TREKKO_AMBIENTE === 'homologacao';
// A chave anon é pública por natureza: só permite o que as regras de acesso do banco liberam.
const producao = {
  url: 'https://nyvfwvydcwmbafzxfozk.supabase.co',
  chave: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im55dmZ3dnlkY3dtYmFmenhmb3prIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzU1MDQ4MDQsImV4cCI6MjA5MTA4MDgwNH0.K5F9BhwMpcSU_NsrAdm7ITOBKt_kTO0wKuEp8qvigO0',
};
// A homologação nunca usa o banco de produção: ou recebe um banco próprio, ou roda simulada.
const proprio = process.env.TREKKO_BANCO_URL ? { url: process.env.TREKKO_BANCO_URL.replace(/\/$/, ''), chave: process.env.TREKKO_BANCO_CHAVE ?? '' } : null;
if (homologacao && proprio?.url === producao.url) throw new Error('A homologação não pode apontar para o banco de produção.');
const simulado = homologacao && !proprio;
const banco = simulado ? { url: '', chave: '' } : proprio ?? producao;

// Arquivo lido por Netlify e Cloudflare Pages: lá os endereços aposentados viram 301. O GitHub Pages ignora e usa as páginas de passagem.
// O "!" só existe na Netlify (homologação), onde a página de passagem teria prioridade sobre a regra.
const redirecionamentos = {
  name: 'redirecionamentos',
  hooks: {
    'astro:build:done': ({ dir }) => {
      const { regras } = JSON.parse(fs.readFileSync(new URL('./dados/redirecionamentos.json', import.meta.url), 'utf8'));
      fs.writeFileSync(new URL('_redirects', dir), regras.map((r) => `${r.de} ${r.para} 301${homologacao ? '!' : ''}\n`).join(''));
    },
  },
};

export default defineConfig({
  integrations: [redirecionamentos],
  site: 'https://www.trekko.com.br',
  // "preserve" mantém os endereços que já existem: /trilhas e /blog são arquivos
  // (trilhas.html, blog.html) e as demais páginas são pastas com index.html.
  build: { format: 'preserve', assets: 'ativos', inlineStylesheets: 'never' },
  compressHTML: true,
  devToolbar: { enabled: false },
  vite: {
    define: { __HOMOLOGACAO__: JSON.stringify(homologacao), __SIMULADO__: JSON.stringify(simulado), __BANCO__: JSON.stringify(banco) },
    build: { assetsInlineLimit: 0 },
    esbuild: { jsx: 'automatic', jsxImportSource: 'preact' },
  },
});
