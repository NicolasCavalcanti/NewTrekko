// Sobe a função "formularios" na porta 54331, sem chave do Resend: as mensagens ficam gravadas e nenhum e-mail sai
const orig = Deno.serve.bind(Deno);
// deno-lint-ignore no-explicit-any
(Deno as any).serve = (h: any) => orig({ port: 54331, hostname: '127.0.0.1' }, h);
await import('../functions/formularios/index.ts');
