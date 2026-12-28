// Sobe a função "formularios" na porta 54331, sem chave do Resend: as mensagens ficam gravadas e nenhum e-mail sai
const { tratar } = await import('../functions/formularios/index.ts');
Deno.serve({ port: 54331, hostname: '127.0.0.1' }, tratar);
