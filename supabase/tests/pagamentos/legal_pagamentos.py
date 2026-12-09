"""Insere as seções de pagamento por PIX nos Termos de Uso, na Política de Privacidade e na Política de Guias.
RASCUNHO para revisão jurídica: publicar só na ativação dos pagamentos, depois do OK do Nicolas.
Uso: python3 legal_pagamentos.py <raiz do site> [--arrependimento]"""
import os
import re
import sys

ROOT = sys.argv[1]
ARREP = '--arrependimento' in sys.argv
DATA = '9 de dezembro de 2026'
MP = 'Mercado Pago (Mercado Pago Instituição de Pagamento Ltda., CNPJ 10.573.521/0001-91)'


def rd(p):
    return open(os.path.join(ROOT, p), encoding='utf-8').read()


def wr(p, t):
    open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(t)


def once(t, old, new, label):
    n = t.count(old)
    assert n == 1, (label, n, old[:80])
    return t.replace(old, new)


def add_section(t, after_id, sid, html, toc_label, toc_after_href):
    """Insere a seção depois do bloco .policy-section id=after_id e o item no índice depois do link toc_after_href."""
    m = re.search(r'<div class="policy-section" id="%s">' % re.escape(after_id), t)
    assert m, after_id
    # fim do bloco: próximo <div class="policy-section" ou fim da coluna de conteúdo
    nxt = t.find('<div class="policy-section"', m.end())
    end = nxt if nxt != -1 else None
    if end is None:
        # último bloco: fecha no primeiro </div> que equilibra as aberturas
        depth, i = 0, m.start()
        for mm in re.finditer(r'<div\b|</div>', t[m.start():]):
            depth += 1 if mm.group(0).startswith('<div') else -1
            if depth == 0:
                end = m.start() + mm.end()
                break
    block = f'\n      <div class="policy-section" id="{sid}">\n{html}\n      </div>\n\n      '
    t = t[:end] + block + t[end:]
    li = re.search(r'<li><a href="#%s">[^<]*</a></li>' % re.escape(toc_after_href), t)
    if li:
        t = t[:li.end()] + f'\n      <li><a href="#{sid}">{toc_label}</a></li>' + t[li.end():]
    return t


arrep_li = ('        <li><strong>Arrependimento:</strong> compras feitas pelo site também podem ser canceladas com reembolso integral '
            'em até 7 dias do pagamento, se faltarem pelo menos 48 horas para o dia da expedição (art. 49 do Código de Defesa do Consumidor).</li>\n'
            if ARREP else '')

TERMOS = f'''        <h2>11. Reservas pagas pelo site: pagamento, cancelamento e reembolso</h2>
        <p>Algumas expedições anunciadas por guias podem ser reservadas e pagas pelo site, por PIX. Nesses casos:</p>
        <ul>
        <li><strong>Quem presta o serviço:</strong> a expedição é organizada e conduzida pelo guia indicado na página da expedição. O Trekko intermedeia a reserva e o pagamento.</li>
        <li><strong>Forma de pagamento:</strong> só PIX. O PIX é gerado e processado pelo {MP}, instituição de pagamento, e o valor é recebido na conta do Trekko (CNPJ 62.286.383/0001-63). Você paga o preço anunciado, sem acréscimos.</li>
        <li><strong>Vaga reservada:</strong> ao gerar o PIX, a vaga fica guardada por 30 minutos. Sem pagamento nesse prazo, a vaga é liberada e nada é cobrado. A reserva só é confirmada quando o pagamento é recebido.</li>
        <li><strong>Cancelamento pelo viajante:</strong> até 7 dias antes da data da expedição, o reembolso é integral. Com menos de 7 dias, não há reembolso, salvo nos casos abaixo. Depois do início da expedição não é possível cancelar pelo site.</li>
{arrep_li}        <li><strong>Cancelamento pelo guia ou expedição não realizada:</strong> todos os viajantes que pagaram recebem o valor integral de volta, inclusive quem já tinha desistido.</li>
        <li><strong>Contestação:</strong> se o guia não comparecer ou a expedição não for realizada, abra uma contestação em Minhas Reservas, a partir da data da expedição e até o fim do 2º dia útil depois do término. O repasse ao guia fica suspenso até a análise do Trekko, que pode pedir informações às duas partes. Contestação aceita dá reembolso integral.</li>
        <li><strong>Como o reembolso é feito:</strong> por PIX, para a conta que fez o pagamento, em geral em poucos minutos.</li>
        <li><strong>Repasse ao guia:</strong> o Trekko guarda o valor até o fim do prazo de contestação e então o transfere ao guia por PIX, descontados a taxa de serviço do Trekko (4% do valor da reserva) e a tarifa do Mercado Pago sobre o PIX recebido (0,99%).</li>
        </ul>'''

PRIV = f'''        <h2>11. Pagamentos por PIX</h2>
        <p>Quando você reserva uma expedição paga pelo site:</p>
        <ul>
        <li><strong>Dados enviados ao Mercado Pago:</strong> o e-mail da conta de quem reserva, o valor e a descrição da reserva. O {MP} gera e processa o PIX e trata como controlador, segundo a política de privacidade dele e as regras do Banco Central, os dados do pagamento, inclusive os dados de quem paga que o banco do pagador envia no PIX.</li>
        <li><strong>O que o Trekko guarda:</strong> o identificador do PIX no Mercado Pago, a reserva, o valor, as datas e a situação do pagamento e do reembolso. O Trekko não pede nem guarda CPF ou dados bancários de quem paga.</li>
        <li><strong>O que o guia vê:</strong> o nome e o e-mail de quem reservou a expedição dele e o número de vagas, para organizar a saída. No painel financeiro aparece só o primeiro nome.</li>
        <li><strong>Guias:</strong> para receber os repasses, o guia informa CPF ou CNPJ, nome do titular e chave PIX. O Trekko guarda esses dados e os usa para conferir a titularidade e enviar os repasses por PIX pela conta do Trekko no Mercado Pago.</li>
        <li><strong>Base legal:</strong> execução do contrato (art. 7º, V, da LGPD) e cumprimento de obrigação legal ou regulatória (art. 7º, II).</li>
        <li><strong>Retenção:</strong> os registros de pagamentos, reembolsos e repasses ficam guardados por 5 anos depois da operação, por exigência fiscal e contábil, mesmo que a conta seja excluída.</li>
        </ul>'''

GUIAS = '''        <h2>11. Reservas pagas e repasses por PIX</h2>
        <ul>
        <li><strong>Taxa:</strong> o perfil continua gratuito. Nas reservas pagas pelo site, o Trekko retém 4% do valor de cada reserva como taxa de serviço; a tarifa do Mercado Pago sobre cada PIX recebido (0,99%) também é descontada do repasse.</li>
        <li><strong>Quando o guia recebe:</strong> por PIX, depois de 2 dias úteis do fim da expedição (prazo para os viajantes contestarem), na chave cadastrada no painel Financeiro.</li>
        <li><strong>Chave PIX:</strong> precisa estar no CPF ou CNPJ informado pelo guia. O Trekko confere os dados antes do primeiro repasse e não envia repasse para chave de outro titular. Trocar a chave faz o cadastro voltar para análise.</li>
        <li><strong>Cancelamentos:</strong> se o guia cancelar a expedição, todos os viajantes recebem reembolso integral e não há repasse. Se o viajante desistir sem direito a reembolso, o valor entra no repasse.</li>
        <li><strong>Contestações:</strong> a reserva contestada fica fora do repasse até a análise. Se a contestação for aceita, o viajante é reembolsado; se não, o valor é repassado.</li>
        <li><strong>Tributos:</strong> o guia é responsável pelos tributos sobre os valores que recebe.</li>
        </ul>'''

# Termos de Uso
t = rd('termos-de-uso/index.html')
t = add_section(t, 'atualizacoes', 'pagamentos', TERMOS, 'Reservas pagas', 'atualizacoes')
t = re.sub(r'Última revisão: [^<]+</span>', f'Última revisão: {DATA}</span>', t, count=1)
wr('termos-de-uso/index.html', t)

# Privacidade
p = rd('privacidade/index.html')
last = re.findall(r'<div class="policy-section" id="([^"]+)">', p)[-1]
p = add_section(p, last, 'pagamentos', PRIV, 'Pagamentos por PIX', last)
p = once(p, '<strong>Provedores de infraestrutura:</strong>',
         f'<strong>{MP}:</strong> e-mail de quem reserva uma expedição paga pelo site, valor e descrição da reserva, para gerar o PIX (veja <a href="#pagamentos">Pagamentos por PIX</a>).</li>\n          <li><strong>Provedores de infraestrutura:</strong>',
         'priv-share') if '<li><strong>Provedores de infraestrutura:</strong>' in p else p
wr('privacidade/index.html', p)

# Política de Guias
g = rd('politica-de-guias/index.html')
g = add_section(g, 'planos', 'repasses', GUIAS, 'Reservas pagas e repasses', 'planos')
g = once(g, 'Caso novos planos pagos sejam introduzidos no futuro',
         'Nas reservas pagas pelo site há uma taxa de serviço de 4% por reserva (veja a seção 11). Caso novos planos pagos sejam introduzidos no futuro',
         'guias-planos')
g = re.sub(r'Última atualização: [^<]+</span>', f'Última atualização: {DATA}</span>', g, count=1)
wr('politica-de-guias/index.html', g)
print('ok', 'com arrependimento' if ARREP else 'sem arrependimento')
