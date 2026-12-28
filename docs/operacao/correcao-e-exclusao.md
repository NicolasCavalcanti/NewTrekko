# Correção e exclusão de dados de guias

Canal: formulário em `/remocao-ou-atualizacao-de-dados/` ou contato@trekko.com.br. Prazo prometido no site: 10 dias úteis.

## Correção

1. Dado do Cadastur errado (nome, categoria, validade): oriente a corrigir no portal do Cadastur. A próxima carga traz o valor novo.
2. Dado do perfil do Trekko: Administração, Perfis de guia, Analisar.

## Exclusão

1. **Confirme a identidade** com o mínimo: o pedido chega do e-mail do registro ou a pessoa confirma o número. Não peça documento se isso bastar.
2. **Registre na Central LGPD** (privada): `python3 ferramentas/cadastur/lgpd.py codigos --cert NÚMERO --email E-MAIL` gera os códigos. Só o código entra no registro, nunca o número ou o e-mail.
3. **Atualize o segredo** `LGPD_REGISTRO` do GitHub com a exportação nova da Central.
4. **Retire da base**: fluxo Cadastur com "Só retirar quem entrou no registro de exclusão". Aprove o pull request.
5. **Apague o perfil** em Administração, Perfis de guia, Excluir, se houver.
6. **Publique**.
7. **Confira**: busca por nome e `/guia/?n=NÚMERO` não acham nada.
8. **Responda à pessoa** e marque a mensagem como respondida.

## O que impede a volta

| Caminho | Barreira |
|---|---|
| Nova planilha do Cadastur | importação consulta o registro e para se ele faltar |
| Desfazer uma carga | a versão anterior volta já sem os excluídos |
| Publicar | o fluxo procura excluídos em todos os arquivos antes de trocar o site |
| Voltar para uma versão antiga do site | a mesma conferência; se achar alguém, não publica |

Limite conhecido: o histórico do Git, público, guarda versões antigas do arquivo de guias. Tirar de lá exige reescrever o histórico e pedir ao GitHub a limpeza de cópias. É decisão à parte.

Reverter uma exclusão só a pedido do próprio titular, retirando o código na Central. Uma carga nova nunca faz isso.

## Guarda

| Dado | Onde | Por quanto tempo |
|---|---|---|
| Planilha bruta | pasta temporária | apagada no fim da carga |
| Registro e chave de exclusão | Central LGPD e segredos do GitHub | enquanto o diretório existir |
| Mensagens dos formulários | Supabase, `forms.mensagens` | proposta: 12 meses após resposta. **Não há rotina automática; depende de decisão** |
| Registro de ações da equipe | Supabase, `adm.registro` | proposta: 5 anos |
| Cobranças e repasses | Supabase, `billing` | prazo fiscal, a confirmar com a contabilidade |
