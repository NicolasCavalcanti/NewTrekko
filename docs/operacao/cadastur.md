# Base de guias do Cadastur

Fonte: [dados abertos do Ministério do Turismo](https://dados.turismo.gov.br/), guias de turismo, licença ODbL, publicação trimestral. A verificação semanal é decisão do Trekko, não promessa do ministério.

## Como roda

O fluxo **Cadastur** roda toda segunda, 6h de Brasília, e também à mão (GitHub, Actions, Cadastur, Run workflow). Sem planilha nova, termina em "Sem novidade". Com planilha nova, abre um pull request com o resumo. Só vai ao ar depois de aprovar e rodar **Publicar**.

Para ligar: segredos `LGPD_REGISTRO` e `LGPD_CHAVE` no repositório, exportados da Central LGPD, e a opção "Allow GitHub Actions to create and approve pull requests" (Settings, Actions, General). Sem essa opção a base nova fica pronta em uma branch `dados/cadastur-…`, o fluxo termina com erro e o resumo traz o link para abrir o pull request à mão. Um pull request aberto pelo robô não dispara o **Conferir** sozinho: feche e reabra pela interface, ou rode os testes antes de aprovar.

| Etapa | Regra |
|---|---|
| Descoberta | consulta o portal e compara trimestre e versão do arquivo |
| Entrada | CSV, XLS ou XLSX; só as colunas da lista são lidas. CPF, nascimento e documento nunca saem da planilha, que é apagada no fim |
| Preparação | pasta temporária; a base publicada não é tocada |
| Validação | tabela abaixo |
| Reconciliação | número do Cadastur é a chave, com zeros à esquerda preservados; nome sozinho não identifica ninguém |
| Exclusão | consulta ao registro protegido. Sem registro ou com chave errada, para |
| Troca | atômica; guarda a versão anterior |
| Registro | `dados/cadastur/manifesto.json` e resumo do job |

Quem some da planilha não é apagado nem dado como cancelado: ganha a marca "não aparece na base mais recente". Texto, contato e autorização do guia ficam no banco, em `adm.perfis_guia`, e a carga não encosta neles.

## Validações

Valores em `dados/cadastur/limites.json`. Responsável: Produto (Nico). São iniciais, calculados com o 2T2026; reveja depois de duas cargas.

| Regra | Limite | Aceita exceção |
|---|---|---|
| Linhas mínimas | 30.000 | não |
| Variação do total | 10% | sim |
| Número fora do formato | 0,5% | sim |
| Número repetido | 0,1% | sim |
| UF inválida | 0,2% | sim |
| Validade ilegível | 0,5% | sim |
| Mesmo número, nome sem palavra em comum | 0,2% | sim |
| Registros novos | 10% da base | sim |
| Ausentes novos | 10% da base | sim |
| Registros perdidos | 0 | não |
| Contato exposto | 0 | não |

Para aceitar uma exceção, leia o resumo, entenda a causa e rode com `regra=motivo`. O motivo fica gravado no manifesto.

## Na sua máquina

```bash
export LGPD_REGISTRO=/fora/do/clone/supressao.jsonl LGPD_CHAVE=/fora/do/clone/chave.jsonl
python3 ferramentas/cadastur/importar.py --baixar            # ensaio: mostra as contas e não grava
python3 ferramentas/cadastur/importar.py --baixar --gravar
python3 ferramentas/cadastur/importar.py --desfazer          # volta à anterior, já sem os excluídos
```

## Estado em 28/12/2026

- Antes da carga: 56.188 registros. O trimestre de origem não foi registrado pela importação antiga, e o site diz isso.
- Testado com pessoas inventadas: 36 casos, entre eles arquivo vazio, coluna faltando, repetição do mesmo arquivo, desfazer e exclusão.
- 3T2026 gravado pelo fluxo em 28/12, com o registro da Central LGPD: 61.361 registros, 5.174 novos, 4 fora por pedido de exclusão ([pull request 216](https://github.com/NicolasCavalcanti/NewTrekko/pull/216)).

### Ensaio de leitura do 3T2026

Feito em 28/12/2026 com a planilha real (publicada em 03/12/2026, 6,1 MB), só na memória. Não consultou o registro de exclusão, por isso nada foi gravado; os totais finais podem cair com as exclusões.

| Medida | Resultado | Limite |
|---|---:|---:|
| Linhas lidas (45.004 de pessoa física e 2.300 de jurídica) | 47.304 | mínimo 30.000 |
| Número, UF ou validade inválidos | 0 | 0,5%, 0,2% e 0,5% |
| Números repetidos, para revisão | 3 | 0,1% |
| Encontrados na base atual | 42.120 | |
| Deles, com algum dado atualizado | 8.257 | |
| Mesmo número, nome sem palavra em comum | 0 | 0,2% |
| Novos | 5.178 (9,2%) | 10% |
| Ausentes com certificado ainda na validade | 390 (0,7%) | 10% |
| Total da base depois | 61.365 | |
| Segunda leitura da mesma planilha | nenhuma mudança | |

O ensaio achou três defeitos que os dados inventados escondiam, já corrigidos e com teste: o portal chama os arquivos de "Terceiro Trimestre 2026", as colunas vêm como "Categoria(s)" e "Segmento(s)", e a aba de pessoa jurídica traz "Nome do Responsável". A base atual também tem um guia em dobro, com e sem o zero inicial; a carga mantém o registro de validade mais longa.
