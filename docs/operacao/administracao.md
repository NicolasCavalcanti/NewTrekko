# Administração

Endereço: `/administracao/`. Depende da migração `008_administracao.sql`, aplicada em produção em 28/12/2026. A tela só aparece quando o site novo for publicado.

## Primeiro acesso

1. Crie a conta em `/perfil/?cadastrar=1` e confirme o e-mail.
2. No SQL Editor do Supabase: `select adm.definir_papel('email-da-conta', 'admin');`
3. Ative a verificação em duas etapas na conta do Supabase e na do GitHub.

| Papel | Vê e faz |
|---|---|
| Atendimento | mensagens e perfis de guia |
| Financeiro | chaves PIX, contestações, repasses, cobranças |
| Administrador | tudo, mais a equipe e o registro de ações |

As regras ficam no banco: chamar a API sem o papel certo devolve erro. Toda ação fica no registro (aba **Equipe**).

## Rotina do dia

1. **Resumo**: mostra só o que espera por você. "Pedidos sobre dados pessoais" vem primeiro, com prazo de 10 dias úteis.
2. **Mensagens**: responda por e-mail e marque como respondida. Pedido de ativação: **Abrir perfil para análise**.
3. **Perfis de guia**: confira no portal do Cadastur se o número é da pessoa e se o contato é dela. Só aparece no site o perfil com titularidade confirmada **e** conteúdo aprovado **e** "Mostrar no site". Contato só com autorização do guia. Isso confirma o vínculo, não a competência do profissional.
4. **Financeiro**: aprove a chave PIX quando titular e documento baterem. Recusa e contestação exigem motivo, que o guia ou viajante lê. Regras em [pagamentos](pagamentos-asaas.md).
5. **Conteúdo e dados**: situação da base de guias, política de páginas e lista do conteúdo mais antigo para o mais novo.

## Quando aparece um alerta

| Alerta | O que fazer |
|---|---|
| Avisos por e-mail não saíram | As mensagens estão guardadas. Confira `RESEND_API_KEY` nas funções do Supabase e o domínio no Resend |
| Rotina de pagamentos parada | Supabase, Integrations, Cron: veja o último erro de `trekko-pagamentos-rotina`. Não refaça repasse à mão antes de conferir no Asaas |
| Repasse em `review` | O resultado ficou incerto. Confira no painel do Asaas; o sistema não reenvia sozinho |
| Reembolso com erro | Confira saldo no Asaas; a rotina tenta de novo |
