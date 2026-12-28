#!/usr/bin/env python3
"""Registro de supressão LGPD do Trekko: consulta obrigatória antes de qualquer carga de dados de guias.

Quem pediu exclusão não pode voltar ao site por uma nova planilha do CADASTUR, por um arquivo antigo ou pelo gerador.
O registro guarda só códigos HMAC-SHA256 do número do CADASTUR e do e-mail, nunca os valores. Código pseudonimizado
continua sendo dado pessoal: registro e chave ficam na Central LGPD (artefato privado) e NUNCA neste repositório, que é público.

Antes de usar, exporte da Central para uma pasta fora do clone:
    supressao.jsonl   coleção "supressao" (com limit=1000)
    chave.jsonl       documento "chaves/hmac"
e aponte os dois (ou passe --registro e --chave):
    export LGPD_REGISTRO=/caminho/supressao.jsonl LGPD_CHAVE=/caminho/chave.jsonl

Comandos:
    lgpd.py codigos  --cert 12345678901 --email nome@exemplo.com     códigos para gravar no registro
    lgpd.py conferir --site dist                                     procura excluídos nos arquivos; sai com 1 se achar
Para tirar do site quem entrou no registro depois da última carga: importar.py --so-supressao --gravar

Sem registro ou com a chave errada, tudo para com erro: carga sem consulta não roda.
"""
import argparse, base64, glob, hashlib, hmac, json, os, re, sys


class ErroLGPD(SystemExit):
    def __init__(self, texto): super().__init__('LGPD: ' + texto)


def so_cert(x): return re.sub(r'^0+', '', re.sub(r'\D', '', str(x or '')))
def so_email(x): return str(x or '').strip().lower()


def ler_docs(caminho):
    """Lê a exportação do banco da Central: um documento por linha (id, data, ...) ou uma lista JSON."""
    if not caminho: raise ErroLGPD('falta o registro de supressão ou a chave (LGPD_REGISTRO e LGPD_CHAVE). A carga não roda sem essa consulta.')
    try: t = open(caminho, encoding='utf-8').read().strip()
    except OSError as e: raise ErroLGPD(f'não consegui abrir {os.path.basename(caminho)}: {e.strerror}')
    try: docs = json.loads(t) if t.startswith('[') else [json.loads(l) for l in t.splitlines() if l.strip()]
    except ValueError: raise ErroLGPD(f'{os.path.basename(caminho)} não está no formato exportado pela Central.')
    return [d for d in docs if isinstance(d, dict) and isinstance(d.get('data'), dict)]


class Registro:
    def __init__(self, registro=None, chave=None, completo=False):
        ch = ler_docs(chave or os.environ.get('LGPD_CHAVE'))
        try: self._k = base64.b64decode(ch[0]['data']['k'], validate=True)
        except (IndexError, KeyError, ValueError, TypeError): raise ErroLGPD('arquivo de chave inválido.')
        if len(self._k) != 32: raise ErroLGPD('a chave precisa ter 32 bytes.')
        docs = ler_docs(registro or os.environ.get('LGPD_REGISTRO'))
        if len(docs) in (100, 1000) and not completo:
            raise ErroLGPD(f'a exportação tem exatamente {len(docs)} linhas e pode estar cortada. Exporte com limit=1000, siga o nextCursor e use --completo.')
        self.s = {d['id']: d['data'] for d in docs}
        if self.codigo('conferencia', 'trekko') not in self.s: raise ErroLGPD('esta chave não corresponde a este registro (marca de conferência ausente).')

    def resumo(self):
        """Só a quantidade. Serve para saber se o segredo do GitHub está atrás da Central."""
        return f'Registro de exclusão com {len(self.s) - 1} código(s).'

    def codigo(self, tipo, valor): return hmac.new(self._k, f'{tipo}:{valor}'.encode(), hashlib.sha256).hexdigest()[:32]
    def cert(self, x): return self.codigo('cert', so_cert(x))
    def email(self, x): return self.codigo('email', so_email(x))

    def escopo(self, cert=None, email=None):
        """'total' (sai do site e do mailing), 'comunicacao' (só do mailing) ou None."""
        a = [self.s.get(c, {}).get('esc') for c in ([self.cert(cert)] if so_cert(cert) else []) + ([self.email(email)] if so_email(email) else [])]
        return 'total' if 'total' in a else 'comunicacao' if 'comunicacao' in a else None


def achados_no_site(reg, raiz):
    """Quantos excluídos aparecem em cada arquivo público de guias. Não mostra quem são.
    Aceita a pasta publicada (data/guias e data/guia) e a fonte (dados/cadastur/guias)."""
    tot, out = lambda n: reg.escopo(n) == 'total', {}
    for p in sorted(glob.glob(os.path.join(raiz, '**', 'guias', '*.json'), recursive=True) + glob.glob(os.path.join(raiz, '**', 'guia', '*.json'), recursive=True) + glob.glob(os.path.join(raiz, 'data', 'guides.json'))):
        with open(p, encoding='utf-8') as f: d = json.load(f)
        n = sum(any(tot(x) for x in ((r.get('cadasturNumber'), r.get('officialCadasturNumber')) if isinstance(r, dict) else (r[1],))) for r in d) if isinstance(d, list) else sum(tot(k) for k in d)
        if n: out[os.path.relpath(p, raiz)] = n
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('comando', choices=['codigos', 'conferir']); a.add_argument('--registro'); a.add_argument('--chave')
    a.add_argument('--site'); a.add_argument('--cert'); a.add_argument('--email'); a.add_argument('--completo', action='store_true')
    o = a.parse_args(); reg = Registro(o.registro, o.chave, o.completo)
    if o.comando == 'codigos':
        print(json.dumps({**({'cert': reg.cert(o.cert)} if so_cert(o.cert) else {}), **({'email': reg.email(o.email)} if so_email(o.email) else {})})); return
    if not o.site: a.error('--site é obrigatório')
    print(reg.resumo())
    r = achados_no_site(reg, o.site); print('nenhum excluído nos arquivos do site' if not r else 'EXCLUÍDOS NO SITE: ' + json.dumps(r)); sys.exit(1 if r else 0)


if __name__ == '__main__': main()
