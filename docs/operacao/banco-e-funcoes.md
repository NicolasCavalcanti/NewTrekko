# Banco e funções

Projeto de produção: `nyvfwvydcwmbafzxfozk`. As migrações rodam à mão no SQL Editor, uma vez, na ordem.

| Arquivo | Produção | Observação |
|---|---|---|
| 001 a 003 | base anterior | expedições, inscrições e chaves PIX |
| 004, 005 | aplicadas em 09/12/2026 | pagamentos e agendamento |
| 006, 007 | aplicadas em 10/12/2026 | refeitas a partir do banco de produção em 28/12/2026 |
| 008 | aplicada em 28/12/2026 | administração e perfis de guia |
| 009 | aplicada em 28/12/2026 | deixa o guia alterar a própria expedição |
| 010 | aplicada em 28/12/2026 | preço escrito com ponto de milhar: "1.350" vale R$ 1.350,00, na página e no Pix |

### Comparação com a produção (28/12/2026)

Lida pelo conector do Supabase, sem alterar nada. Funções (84), colunas, regras, índices e visões de `public`, `billing` e `forms` têm o mesmo hash no banco local e no de produção, com duas exceções:

- `billing.painel_chaves_pix.email` é `varchar` em produção e `text` no teste, porque a tabela de contas local é simplificada. Sem efeito.
- Faltava em produção a regra que deixa o guia alterar a própria expedição. A 009 repôs.

O código de `formularios` foi copiado da versão publicada; não precisa publicar de novo. A função antiga `create-mp-checkout` (Mercado Pago) continua ativa e o site novo não a usa.

## Antes de publicar esta versão

1. **Cópia de segurança.** O plano gratuito do Supabase não inclui cópia automática. Faça `pg_dump` pela conexão do painel e guarde fora do repositório.
2. **Comparar com a produção.** Feito em 28/12/2026. Repita se alguém mexer no banco pelo painel.
3. **Aplicar a 008 e a 009** e criar o primeiro administrador. Feito em 28/12/2026; funções, colunas e políticas conferidas por hash.
4. **Conferir**: `/administracao/` abre para o administrador e recusa uma conta comum.

A 008 só acrescenta: esquema `adm`, tabelas próprias e funções `adm_*` e `perfil_publico`. O site atual continua funcionando com ela, então voltar o site não exige voltar o banco. As reservas e pagamentos recebidos depois da troca ficam preservados.

## Segredos das funções

`ASAAS_API_KEY`, `ASAAS_WEBHOOK_TOKEN` e demais em [pagamentos](pagamentos-asaas.md). `RESEND_API_KEY` ainda não existe em produção: sem ele, a mensagem do formulário é gravada, mas ninguém recebe aviso por e-mail.

## Testar numa máquina limpa

`npm run teste:servidor` monta um banco local, um Supabase falso e um Asaas falso. Nada sai da máquina.
