# Correção e exclusão de dados de guias

Canal: formulário em `/remocao-ou-atualizacao-de-dados/` ou contato@trekko.com.br. Prazo prometido no site: 10 dias úteis.

## Correção

1. Dado do Cadastur errado (nome, categoria, validade): oriente a corrigir no portal do Cadastur. A próxima carga traz o valor novo.
2. Dado do perfil do Trekko: Administração, Perfis de guia, Analisar.

## Exclusão

1. **Confirme a identidade** com o mínimo: o pedido chega do e-mail do registro, traz nome e e-mail iguais aos do Cadastur ou a pessoa confirma o número. Não peça documento se isso bastar.
2. **Registre na Central LGPD** (privada): `python3 ferramentas/cadastur/lgpd.py codigos --cert NÚMERO --email E-MAIL` gera os códigos. Só o código entra no registro, nunca o número ou o e-mail.
3. **Retire da base**, em um clone limpo da `main`, com o registro e a chave exportados da Central para fora do clone: `python3 ferramentas/cadastur/importar.py --so-supressao --gravar --registro ARQUIVO --chave ARQUIVO`. Ele para se forem mais de 5 pessoas de uma vez e confere que só elas saíram.
4. **Abra o pull request** com o título "Atualiza a base de guias". O repositório é público: não diga quem saiu nem por quê. Só `dados/cadastur/` pode mudar.
5. **Publique.** Antes, veja se a `main` tem outra mudança ainda fora do ar, porque ela iria junto.
6. **Confira**: `lgpd.py conferir --site PASTA` em um clone novo da `gh-pages` não acha ninguém, e a busca por nome e `/guia/?n=NÚMERO` também não.
7. **Atualize o segredo** `LGPD_REGISTRO` do GitHub com a exportação nova da Central. Sem isso, a próxima planilha do Cadastur pode trazer a pessoa de volta. Os fluxos mostram quantos códigos o segredo tem.
8. **Apague o perfil** em Administração, Perfis de guia, Excluir, se houver.
9. **Responda à pessoa** e marque a mensagem como respondida.

Sem terminal: faça o passo 7 antes e rode o fluxo Cadastur com "Só retirar quem entrou no registro de exclusão" no lugar do passo 3.

Pedido feito pelo formulário fica em Administração, Mensagens. Ele só chega à caixa de e-mail quando a chave do Resend estiver configurada, então olhe as duas listas.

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
