// Sobe a função "pagamentos" localmente na porta 54330 (o Supabase ignora a porta; aqui precisamos dela)
const orig = Deno.serve.bind(Deno);
// deno-lint-ignore no-explicit-any
(Deno as any).serve = (h: any) => orig({ port: 54330, hostname: '127.0.0.1', onListen: () => console.log('funcao em 54330') }, h);
await import('../../functions/pagamentos/index.ts');
