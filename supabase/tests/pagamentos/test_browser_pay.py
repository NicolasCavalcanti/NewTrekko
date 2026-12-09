"""Testes no navegador (Playwright) das telas de pagamento, com o app real da cópia local do site e o backend local:
navegador → (rota) → Supabase falso 54321 → Postgres 54329 / função 54330 → Mercado Pago simulado 54340.
Uso: python3 tests/test_browser_pay.py [base]   (precisa do ghp_server.py servindo /home/claude/newtrekko na 8765)"""
import base64
import json
import sys
import time
import urllib.request

import psycopg
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8765'
SBX = 'https://nyvfwvydcwmbafzxfozk.supabase.co'
FAKE = 'http://127.0.0.1:54321'
MP = 'http://127.0.0.1:54340'
KEY = 'sb-nyvfwvydcwmbafzxfozk-auth-token'
DSN = 'host=/tmp/pgt port=54329 user=postgres dbname=trekko'
GUIDE = 'aaaaaaaa-0000-0000-0000-000000000001'
ANA = 'bbbbbbbb-0000-0000-0000-000000000002'
BIA = 'cccccccc-0000-0000-0000-000000000003'
SHOTS = '/home/claude/work/pag/shots'
results = []
conn = psycopg.connect(DSN, autocommit=True)


def check(name, cond, detail=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  — {detail}'))


def q(sql, *a):
    with conn.cursor() as c:
        c.execute(sql, a)
        try:
            return c.fetchall()
        except psycopg.ProgrammingError:
            return None


def q1(sql, *a):
    r = q(sql, *a)
    return r[0][0] if r else None


def b64(d):
    return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')


def session(uid, email, meta):
    exp = int(time.time()) + 7200
    tok = b64({'alg': 'HS256', 'typ': 'JWT'}) + '.' + b64({'sub': uid, 'aud': 'authenticated', 'role': 'authenticated', 'exp': exp,
                                                            'email': email, 'session_id': 's-' + uid[:4]}) + '.c2ln'
    user = {'id': uid, 'aud': 'authenticated', 'role': 'authenticated', 'email': email, 'email_confirmed_at': '2026-12-01T10:00:00Z',
            'app_metadata': {'provider': 'email'}, 'user_metadata': meta, 'identities': [], 'created_at': '2026-12-01T10:00:00Z'}
    return {'access_token': tok, 'token_type': 'bearer', 'expires_in': 7200, 'expires_at': exp, 'refresh_token': 'rt-' + uid[:4], 'user': user}


def mock(cmd, body=None):
    req = urllib.request.Request(f'{MP}/__mock/{cmd}', data=json.dumps(body or {}).encode(), method='POST',
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def new_ctx(browser, width=1280):
    ctx = browser.new_context(viewport={'width': width, 'height': 900}, permissions=['clipboard-read', 'clipboard-write'])
    ctx.errors = []

    def route(r):
        url = r.request.url
        if url.startswith(BASE):
            return r.continue_()
        if url.startswith(SBX) and getattr(ctx, 'not_deployed', False) and ('/rest/v1/rpc/pay_' in url or '/functions/v1/pagamentos' in url):
            if '/rest/v1/rpc/' in url:
                return r.fulfill(status=404, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'},
                                 body=json.dumps({'code': 'PGRST202', 'message': 'Could not find the function public.x in the schema cache'}))
            return r.fulfill(status=404, content_type='text/plain', headers={'Access-Control-Allow-Origin': '*'}, body='Function not found')
        if url.startswith(SBX):
            try:
                resp = r.fetch(url=FAKE + url[len(SBX):], timeout=60000)
                return r.fulfill(response=resp)
            except Exception as e:  # noqa
                ctx.errors.append(f'rota {url}: {e}')
                return r.abort()
        if url.endswith('.js') or 'gtag' in url or 'adsbygoogle' in url:
            return r.fulfill(status=200, content_type='application/javascript', body='/* stub */')
        return r.fulfill(status=204, body='')
    ctx.route('**/*', route)
    return ctx


def login(ctx, uid, email, meta):
    page = ctx.new_page()
    page.on('pageerror', lambda e: ctx.errors.append(f'{page.url}: {e}'))
    page.on('dialog', lambda d: (ctx.dialogs.append(d.message) if hasattr(ctx, 'dialogs') else None, d.accept()))
    ctx.dialogs = []
    page.goto(BASE + '/sobre/', wait_until='domcontentloaded')
    page.evaluate('([k, v]) => localStorage.setItem(k, v)', [KEY, json.dumps(session(uid, email, meta))])
    page.evaluate("() => localStorage.setItem('trekko_lgpd_consent', JSON.stringify({analytics:false, ads:false, ts:new Date().toISOString()}))")
    return page


def visible(page, text, timeout=8000):
    try:
        page.get_by_text(text, exact=False).first.wait_for(state='visible', timeout=timeout)
        return True
    except Exception:  # noqa
        return False


def tkp(page):
    return page.locator('.tkp-card')


# ── dados
trails = json.loads(open('/home/claude/newtrekko/data/trails.json', encoding='utf-8').read())
trails = trails['trails'] if isinstance(trails, dict) else trails
T = trails[0]
mock('reset')
mock('config', {'autopay_delay': None})
q('alter table public.enrollments disable trigger user'); q('alter table public.expeditions disable trigger user')
q('delete from billing.disputes; delete from billing.charges; delete from billing.payouts; delete from billing.webhook_events;'
  'delete from billing.routine_runs;')
q('delete from public.enrollments where expedition_id > 3'); q('delete from public.expeditions where id > 3')
q('alter table public.enrollments enable trigger user'); q('alter table public.expeditions enable trigger user')
q("update billing.settings set payments_enabled = false, mp_env = 'test', test_autopay = false")
q("update auth.users set raw_user_meta_data = %s where id = %s", json.dumps({'name': 'Gabriel Guia', 'userType': 'guide', 'numericId': 101}), GUIDE)
q("update auth.users set raw_user_meta_data = %s where id = %s", json.dumps({'name': 'Ana Viajante', 'userType': 'trekker', 'numericId': 102}), ANA)
q("update auth.users set raw_user_meta_data = %s where id = %s", json.dumps({'name': 'Bia Viajante', 'userType': 'trekker', 'numericId': 103}), BIA)
q("""update public.guide_pix_keys set pix_key_type = 'email', pix_key_value = 'gabriel@example.com', holder_name = 'Gabriel Guia',
     document_type = 'cpf', document_number = '11144477735', accepted_terms_at = now() where user_id = %s""", GUIDE)
q("select billing.aprovar_chave_pix(%s)", GUIDE)


def new_exp(price, days=40, title='Travessia de teste'):
    return q1("""insert into public.expeditions (guide_id, guide_name, trail_id, trail_name, title, start_date, capacity, available_spots, price,
                 meeting_point, status) values (%s, 'Gabriel Guia', %s, %s, %s, (now() + make_interval(days => %s))::date + time '15:00', 6, 6, %s,
                 'Portaria do parque, 6h', 'active') returning id""", GUIDE, T['id'], T['name'], title, days, price)


EXP = new_exp('180')
ANA_META = {'name': 'Ana Viajante', 'userType': 'trekker', 'numericId': 102}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])

    # ═══ B1: pagamentos desligados (estado em que o site fica até a ativação) ═══
    ctx = new_ctx(browser)
    page = login(ctx, ANA, 'ana@example.com', ANA_META)
    page.goto(f'{BASE}/expedicao/{EXP}', wait_until='load')
    page.get_by_role('button', name='Participar desta expedição').click()
    dlg = page.get_by_role('dialog')
    check('B1 diálogo mostra a política nova (7 dias, sem a faixa de 50%)',
          visible(page, 'Até 7 dias antes da data: reembolso integral por PIX') and page.get_by_text('reembolso de 50%').count() == 0)
    page.get_by_role('button', name='Pagar e Reservar').click()
    ok = visible(page, 'As reservas com pagamento pelo site abrem em breve')
    check('B1 pagamentos desligados: aviso "em breve" e nenhuma vaga reservada', ok and
          q1('select count(*) from public.enrollments where expedition_id=%s', EXP) == 0 and
          q1('select available_spots from public.expeditions where id=%s', EXP) == 6)
    check('B1 sem "combine o pagamento com o guia"', page.get_by_text('para combinar o pagamento').count() == 0)
    tkp(page).get_by_role('button', name='Entendi').click()
    page.wait_for_timeout(300)
    check('B1 o botão continua "Participar" (não marcou como inscrito)', page.get_by_role('button', name='Participar desta expedição').count() == 1)
    check('B1 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()

    # ═══ B2: compra completa com PIX ═══
    q("update billing.settings set payments_enabled = true")
    ctx = new_ctx(browser)
    page = login(ctx, ANA, 'ana@example.com', ANA_META)
    page.goto(f'{BASE}/expedicao/{EXP}', wait_until='load')
    page.get_by_role('button', name='Participar desta expedição').click()
    page.get_by_role('dialog').get_by_role('button', name='+').click()
    page.get_by_role('button', name='Pagar e Reservar').click()
    tkp(page).wait_for(timeout=10000)
    ok = visible(page, 'Reservar com PIX') and visible(page, 'recebe o valor integral de volta por PIX')
    check('B2 modal de revisão: valor de 2 vagas e prazo de reembolso', ok and visible(page, 'R$ 360,00'))
    btn = tkp(page).get_by_role('button', name='Gerar PIX de R$ 360,00')
    check('B2 botão desabilitado até o aceite dos Termos', btn.is_disabled())
    check('B2 sem pedir CPF; aviso de que o PIX é do Mercado Pago', page.locator('#tkp-cpf').count() == 0 and
          visible(page, 'O PIX é gerado e recebido pelo Mercado Pago') and visible(page, 'O Trekko não pede CPF'))
    page.locator('#tkp-agree').check()
    check('B2 com o aceite, botão liberado', btn.is_enabled())
    check('B2 modal sem texto "null" solto', 'null' not in tkp(page).inner_text())
    page.screenshot(path=f'{SHOTS}/b2_revisao.png')
    btn.click()
    ok = page.locator('img.tkp-qr[src^="data:image/png;base64,"]').first.wait_for(timeout=15000) is None
    code = page.locator('#tkp-code').input_value()
    check('B2 QR Code e copia-e-cola aparecem', code.startswith('000201'), code[:30])
    check('B2 contagem do prazo, aviso do ambiente de testes e link do Mercado Pago', visible(page, 'Pague até') and
          visible(page, 'Ambiente de testes do Mercado Pago') and tkp(page).get_by_role('link', name='Abrir o PIX no Mercado Pago').count() == 1)
    tkp(page).get_by_role('button', name='Copiar código PIX').click()
    clip = page.evaluate('() => navigator.clipboard.readText()')
    check('B2 "Copiar código PIX" copia o código', clip == code and visible(page, 'Copiado!'), clip[:30])
    page.screenshot(path=f'{SHOTS}/b2_qr.png')
    enr = q1('select id from public.enrollments where expedition_id=%s and user_id=%s and status<>%s', EXP, ANA, 'cancelled')
    pid = q1('select mp_order_id from billing.charges where enrollment_id=%s', enr)
    check('B2 reserva pendente segura 2 vagas', q1('select available_spots from public.expeditions where id=%s', EXP) == 4)
    mock('pay', {'id': pid})
    ok = visible(page, 'Pagamento confirmado!', 15000)
    check('B2 notificação do Mercado Pago → modal mostra "Pagamento confirmado!" sozinho', ok and
          q1('select status from public.enrollments where id=%s', enr) == 'confirmed')
    check('B2 modal confirmado sem texto "null" solto', 'null' not in tkp(page).inner_text())
    lk = tkp(page).get_by_role('link', name='Ver minhas reservas')
    cols = lk.evaluate('e => [getComputedStyle(e).color, getComputedStyle(e).backgroundColor]')
    check('B2 botão "Ver minhas reservas" com texto visível (cor ≠ fundo)', cols[0] != cols[1], cols)
    page.screenshot(path=f'{SHOTS}/b2_confirmado.png')
    tkp(page).get_by_role('link', name='Ver minhas reservas').click()
    page.wait_for_url('**/reservas', timeout=10000)
    ok = visible(page, 'Travessia de teste') and visible(page, 'Confirmada')
    check('B2 Minhas Reservas: reserva confirmada com o ponto de encontro', ok and visible(page, 'Portaria do parque, 6h'))
    check('B2 Minhas Reservas: cidade da trilha vem dos dados do site', visible(page, T['city']))
    page.get_by_role('button', name='Cancelar Reserva').click()
    ok = visible(page, 'Você recebe o valor integral (R$ 360,00) de volta por PIX')
    check('B2 diálogo de cancelamento mostra o reembolso calculado', ok)
    page.get_by_role('button', name='Confirmar Cancelamento').click()
    t0 = time.time()
    while time.time() - t0 < 10 and not ctx.dialogs:
        page.wait_for_timeout(200)
    check('B2 cancelamento confirma o reembolso integral', ctx.dialogs and 'reembolso integral de R$ 360,00' in ctx.dialogs[-1], ctx.dialogs)
    page.wait_for_timeout(1500)
    page.reload(wait_until='load')
    ok = visible(page, 'Reembolsado por PIX: R$ 360,00') or visible(page, 'Reembolso por PIX em andamento: R$ 360,00')
    check('B2 depois do reembolso: estado e valor na reserva', ok and (visible(page, 'Reembolsada', 3000) or visible(page, 'Reembolso em andamento', 3000)))
    check('B2 vagas devolvidas', q1('select available_spots from public.expeditions where id=%s', EXP) == 6)
    check('B2 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()

    # ═══ B3: PIX pendente, fechar e voltar a pagar ═══
    ctx = new_ctx(browser)
    page = login(ctx, BIA, 'bia@example.com', {'name': 'Bia Viajante', 'userType': 'trekker', 'numericId': 103})
    page.goto(f'{BASE}/expedicao/{EXP}', wait_until='load')
    page.get_by_role('button', name='Participar desta expedição').click()
    page.get_by_role('button', name='Pagar e Reservar').click()
    tkp(page).wait_for(timeout=10000)
    page.locator('#tkp-agree').check()
    tkp(page).get_by_role('button', name='Gerar PIX de R$ 180,00').click()
    page.locator('img.tkp-qr[src^="data:"]').wait_for(timeout=15000)
    tkp(page).get_by_role('button', name='Fechar', exact=True).click()
    page.wait_for_timeout(500)
    ok = visible(page, 'PIX aguardando pagamento') and page.get_by_role('button', name='Pagar com PIX').count() == 1
    check('B3 fechou o PIX: a página mostra "PIX aguardando pagamento" e "Pagar com PIX"', ok)
    page.goto(f'{BASE}/reservas', wait_until='load')
    ok = visible(page, 'Aguardando Pagamento') and visible(page, 'Pague o PIX até')
    check('B3 Minhas Reservas: aguardando pagamento, com prazo', ok)
    page.get_by_role('button', name='Pagar com PIX').click()
    ok = page.locator('img.tkp-qr[src^="data:"]').first.wait_for(timeout=15000) is None
    check('B3 "Pagar com PIX" reabre o mesmo PIX (sem nova cobrança)', ok and len(mock('state')['orders']) == 2)
    bpid = q1("select c.mp_order_id from billing.charges c join public.enrollments e on e.id = c.enrollment_id where e.user_id=%s and e.expedition_id=%s order by c.id desc limit 1", BIA, EXP)
    mock('pay', {'id': bpid})
    check('B3 pago no app do banco: a tela reaberta confirma sozinha', visible(page, 'Pagamento confirmado!', 15000))
    tkp(page).get_by_role('button', name='Fechar', exact=True).click()
    page.wait_for_timeout(1200)
    check('B3 lista atualiza para "Confirmada"', visible(page, 'Confirmada'))
    check('B3 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()

    # ═══ B4: painel do guia ═══
    ctx = new_ctx(browser)
    page = login(ctx, GUIDE, 'guia@example.com', {'name': 'Gabriel Guia', 'userType': 'guide', 'numericId': 101})
    page.goto(f'{BASE}/perfil?tab=financeiro', wait_until='load')
    ok = visible(page, 'Total em Vendas') and visible(page, 'R$ 180,00')
    check('B4 Financeiro: total em vendas da reserva paga', ok)
    check('B4 Financeiro: reserva aparece só com o primeiro nome', visible(page, 'Bia') and page.get_by_text('Bia Viajante').count() == 0)
    page.get_by_role('tab', name='Dados PIX').click()
    ok = visible(page, 'Dados PIX aprovados') and visible(page, 'Os repasses vão para esta chave.')
    check('B4 Dados PIX: chave aprovada pelo Trekko', ok)
    page.get_by_role('button', name='Atualizar Dados PIX').click()
    ok = visible(page, 'Dados para Recebimento via PIX')
    check('B4 "Atualizar Dados PIX" abre o formulário (antes não abria)', ok)
    page.get_by_role('combobox').nth(1).click()
    page.get_by_role('option', name='Chave Aleatória').click()
    page.get_by_placeholder('Chave aleatória').fill('123e4567-e89b-12d3-a456-426614174000')
    page.get_by_placeholder('Nome completo conforme cadastro no banco').fill('Gabriel Guia')
    for cid in ('intermediation', 'payout', 'contestation'):
        page.locator(f'#{cid}').click()
    page.get_by_role('button', name='Salvar Dados PIX').click()
    ok = visible(page, 'Dados PIX em análise')
    k = q('select pix_key_type, pix_key_value, pix_key_status from public.guide_pix_keys where user_id=%s', GUIDE)[0]
    check('B4 chave aleatória salva inteira (com hífens) e volta para análise', ok and k == ('random', '123e4567-e89b-12d3-a456-426614174000', 'pending'), k)
    check('B4 aviso do painel: dados em análise', visible(page, 'Seus dados PIX estão em análise pelo Trekko'))
    q("select billing.aprovar_chave_pix(%s)", GUIDE)
    # expedição com reserva paga: Remover → cancelar com reembolso
    page.goto(f'{BASE}/perfil?tab=expedicoes', wait_until='load')
    card = page.locator('div.p-6', has_text='Travessia de teste').first
    card.wait_for(timeout=10000)
    card.get_by_role('button', name='Remover').click()
    ok = visible(page, '1 reserva(s) paga(s) recebem reembolso integral por PIX')
    check('B4 Remover expedição com reserva paga: avisa o reembolso', ok)
    page.locator('#tkp-why').fill('Previsão de tempestade')
    tkp(page).get_by_role('button', name='Cancelar e reembolsar').click()
    ok = visible(page, 'Expedição cancelada.', 15000)
    check('B4 expedição cancelada e reembolso pedido', ok and q1('select status from public.expeditions where id=%s', EXP) == 'cancelled' and
          q1("select count(*) from billing.charges where expedition_id=%s and refund_status is not null", EXP) >= 1)
    check('B4 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()

    # ═══ B5: celular (375 px) ═══
    EXP2 = new_exp('95', days=4, title='Bate-volta em 4 dias')
    ctx = new_ctx(browser, width=375)
    page = login(ctx, ANA, 'ana@example.com', ANA_META)
    page.goto(f'{BASE}/expedicao/{EXP2}', wait_until='load')
    page.get_by_role('button', name='Participar desta expedição').click()
    page.get_by_role('button', name='Pagar e Reservar').click()
    tkp(page).wait_for(timeout=10000)
    ok = visible(page, 'Faltam menos de 7 dias para a expedição: se você desistir, não há reembolso')
    check('B5 menos de 7 dias: aviso destacado de que não há reembolso', ok)
    check('B5 sem campo de CPF também no celular', page.locator('#tkp-cpf').count() == 0 and page.locator('#tkp-agree').count() == 1)
    w = page.evaluate('() => [document.documentElement.scrollWidth, document.querySelector(".tkp-card").getBoundingClientRect().width]')
    check('B5 modal cabe em 375 px', w[0] <= 375 and w[1] <= 375, w)
    page.screenshot(path=f'{SHOTS}/b5_celular.png', full_page=False)
    page.keyboard.press('Escape')
    page.wait_for_timeout(300)
    check('B5 Esc fecha o modal sem reservar', tkp(page).count() == 0 and q1('select count(*) from public.enrollments where expedition_id=%s', EXP2) == 0)
    check('B5 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()

    # ═══ B6: site publicado antes do servidor de pagamentos (funções ainda não existem) ═══
    EXP3 = new_exp('120', days=20, title='Antes do servidor')
    LEG = new_exp('150', days=25, title='Reserva antiga sem PIX')
    q("insert into public.enrollments (expedition_id, user_id, user_name, user_email, spots, status) values (%s, %s, 'Ana Viajante', 'ana@example.com', 1, 'confirmed')", LEG, ANA)
    ctx = new_ctx(browser)
    ctx.not_deployed = True
    page = login(ctx, ANA, 'ana@example.com', ANA_META)
    page.goto(f'{BASE}/expedicao/{EXP3}', wait_until='load')
    page.get_by_role('button', name='Participar desta expedição').click()
    page.get_by_role('button', name='Pagar e Reservar').click()
    check('B6 sem servidor: aviso "em breve" e nada reservado', visible(page, 'As reservas com pagamento pelo site abrem em breve') and
          q1('select count(*) from public.enrollments where expedition_id=%s', EXP3) == 0)
    tkp(page).get_by_role('button', name='Entendi').click()
    page.goto(f'{BASE}/expedicao/{LEG}', wait_until='load')
    page.get_by_role('button', name='Cancelar inscrição').click()
    page.get_by_role('button', name='Confirmar Cancelamento').click()
    check('B6 sem servidor: inscrição antiga em expedição paga ainda pode ser cancelada', visible(page, 'Inscrição cancelada com sucesso') and
          q1('select count(*) from public.enrollments where expedition_id=%s', LEG) == 0)
    page.goto(f'{BASE}/reservas', wait_until='load')
    check('B6 sem servidor: Minhas Reservas abre vazia, sem erro', visible(page, 'Nenhuma reserva encontrada'))
    check('B6 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()
    ctx = new_ctx(browser)
    ctx.not_deployed = True
    page = login(ctx, GUIDE, 'guia@example.com', {'name': 'Gabriel Guia', 'userType': 'guide', 'numericId': 101})
    page.goto(f'{BASE}/perfil?tab=financeiro', wait_until='load')
    check('B6 sem servidor: painel financeiro do guia abre com zeros', visible(page, 'Total em Vendas') and visible(page, 'Nenhuma reserva encontrada'))
    page.get_by_role('tab', name='Dados PIX').click()
    page.get_by_role('combobox').nth(1).click()
    page.get_by_role('option', name='E-mail').click()
    page.get_by_placeholder('000.000.000-00').fill('11144477735')
    page.get_by_placeholder('seu@email.com').fill('gabriel@example.com')
    page.get_by_placeholder('Nome completo conforme cadastro no banco').fill('Gabriel Guia')
    for cid in ('intermediation', 'payout', 'contestation'):
        page.locator(f'#{cid}').click()
    page.get_by_role('button', name='Salvar Dados PIX').click()
    check('B6 sem servidor: salvar dados PIX avisa honestamente (antes dizia "salvo" sem salvar)',
          visible(page, 'Pagamentos pelo site ainda não estão disponíveis') and page.get_by_text('Dados PIX salvos').count() == 0)
    check('B6 painel do guia sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()

    # ═══ B7: com servidor, inscrição antiga sem PIX também cancela pelo caminho antigo ═══
    LEG2 = new_exp('150', days=25, title='Reserva antiga 2')
    q("insert into public.enrollments (expedition_id, user_id, user_name, user_email, spots, status) values (%s, %s, 'Ana Viajante', 'ana@example.com', 1, 'confirmed')", LEG2, ANA)
    ctx = new_ctx(browser)
    page = login(ctx, ANA, 'ana@example.com', ANA_META)
    page.goto(f'{BASE}/expedicao/{LEG2}', wait_until='load')
    page.get_by_role('button', name='Cancelar inscrição').click()
    page.get_by_role('button', name='Confirmar Cancelamento').click()
    check('B7 com servidor: inscrição sem cobrança cancela pelo caminho antigo', visible(page, 'Inscrição cancelada com sucesso') and
          q1('select count(*) from public.enrollments where expedition_id=%s', LEG2) == 0)
    check('B7 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()

    # ═══ B8: ambiente de testes com aprovação automática do Mercado Pago (pagador "APRO") ═══
    q("select billing.aprovar_pix_de_teste(true)")
    mock('config', {'autopay_delay': 2.0})
    EXP4 = new_exp('130', days=15, title='Aprovação automática')
    ctx = new_ctx(browser)
    page = login(ctx, BIA, 'bia@example.com', {'name': 'Bia Viajante', 'userType': 'trekker', 'numericId': 103})
    page.goto(f'{BASE}/expedicao/{EXP4}', wait_until='load')
    page.get_by_role('button', name='Participar desta expedição').click()
    page.get_by_role('button', name='Pagar e Reservar').click()
    tkp(page).wait_for(timeout=10000)
    page.locator('#tkp-agree').check()
    tkp(page).get_by_role('button', name='Gerar PIX de R$ 130,00').click()
    check('B8 teste: aviso de que o PIX de teste é aprovado sozinho', visible(page, 'aprovado sozinho em alguns segundos'))
    page.screenshot(path=f'{SHOTS}/b8_teste.png')
    check('B8 teste: confirmação chega sem ninguém pagar', visible(page, 'Pagamento confirmado!', 20000))
    check('B8 sem erros de JavaScript', not ctx.errors, ctx.errors)
    ctx.close()
    q("select billing.aprovar_pix_de_teste(false)")
    mock('config', {'autopay_delay': None})
    browser.close()

ok = sum(1 for _, c in results if c)
print(f'\n{ok}/{len(results)} testes passaram')
sys.exit(0 if ok == len(results) else 1)
