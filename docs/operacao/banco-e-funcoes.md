# Banco e funções

Projeto de produção: `nyvfwvydcwmbafzxfozk`. As migrações rodam à mão no SQL Editor, uma vez, na ordem.

| Arquivo | Produção | Observação |
|---|---|---|
| 001 a 003 | base anterior | expedições, inscrições e chaves PIX |
| 004, 005 | aplicadas em 09/12/2026 | pagamentos e agendamento |
| 006, 007 | há versão equivalente desde 10/12/2026 | **estes arquivos são reconstrução; não rode em produção** |
| 008 | **não aplicada** | administração e perfis de guia |

## Antes de publicar esta versão

1. **Cópia de segurança.** O plano gratuito do Supabase não inclui cópia automática. Faça `pg_dump` pela conexão do painel e guarde fora do repositório.
2. **Comparar 006 e a função `formularios`.** Exporte o esquema `forms` (`pg_dump --schema=forms --schema-only`) e o código da função pelo painel. Compare com `006_formularios.sql` e `supabase/functions/formularios/index.ts`. Vale o de produção: traga as diferenças para o repositório. A 008 usa as colunas `id, tipo, nome, email, assunto, campos, pagina, status, aviso, criada_em, atualizada_em` de `forms.mensagens`; se faltar alguma, ajuste a 008.
3. **Aplicar a 008** em transação e criar o primeiro administrador.
4. **Conferir**: `/administracao/` abre para o administrador e recusa uma conta comum.

A 008 só acrescenta: esquema `adm`, tabelas próprias e funções `adm_*` e `perfil_publico`. O site atual continua funcionando com ela, então voltar o site não exige voltar o banco. As reservas e pagamentos recebidos depois da troca ficam preservados.

## Segredos das funções

`ASAAS_API_KEY`, `ASAAS_WEBHOOK_TOKEN` e demais em [pagamentos](pagamentos-asaas.md). `RESEND_API_KEY` ainda não existe em produção: sem ele, a mensagem do formulário é gravada, mas ninguém recebe aviso por e-mail.

## Testar numa máquina limpa

`npm run teste:servidor` monta um banco local, um Supabase falso e um Asaas falso. Nada sai da máquina.
