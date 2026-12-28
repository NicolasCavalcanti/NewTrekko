/** Dados institucionais e identificadores públicos do site. Um lugar só. */
export const SITE = {
  nome: 'Trekko',
  url: 'https://www.trekko.com.br',
  descricao: 'Fichas de trilhas brasileiras, guias práticos e uma busca de guias de turismo com registro no CADASTUR.',
  email: 'contato@trekko.com.br',
  whatsapp: { texto: '+55 (11) 92676-6312', url: 'https://wa.me/5511926766312' },
  cnpj: '62.286.383/0001-63',
  cidade: 'São Paulo (SP)',
  redes: [
    { nome: 'Instagram', url: 'https://www.instagram.com/trekko.com.br/' },
    { nome: 'TikTok', url: 'https://www.tiktok.com/@trekko.com.br' },
    { nome: 'YouTube', url: 'https://www.youtube.com/@trekkooficial' },
  ],
  imagemPadrao: '/images/og-trekko-dez2026.jpg',
} as const;

export const MEDICAO = { ga4: 'G-S816P190VN', adsense: 'ca-pub-2482023752745520' } as const;

export const HOMOLOGACAO = process.env.TREKKO_AMBIENTE === 'homologacao';

export const absoluto = (caminho: string) => new URL(caminho, SITE.url).href;
