"""Teste de ponta a ponta da função "pagamentos" com o Mercado Pago simulado:
site → função → banco local ← notificações assinadas do Mercado Pago (tópico order).
Precisa de: Postgres local (54329) com a 004, fake_supabase (54321), mock_mp (54340) e a função (54330)."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import sys
import time
import urllib.request
import uuid

import psycopg

SB = 'http://127.0.0.1:54321'
MP = 'http://127.0.0.1:54340'
DSN = 'host=/tmp/pgt port=54329 user=postgres dbname=trekko'
SECRET = 'segredo-das-notificacoes-de-teste'
GUIDE = 'aaaaaaaa-0000-0000-0000-000000000001'
ANA = 'bbbbbbbb-0000-0000-0000-000000000002'
BIA = 'cccccccc-0000-0000-0000-000000000003'
CAIO = 'dddddddd-0000-0000-0000-000000000004'
GUIDE2 = 'eeeeeeee-0000-0000-0000-000000000005'
DONO = 'ffffffff-0000-0000-0000-000000000006'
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


def tok(uid):
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
    return b({'alg': 'HS256'}) + '.' + b({'sub': uid, 'role': 'authenticated', 'exp': 9999999999}) + '.x'


def http(method, url, body=None, headers=None):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers={'Content-Type': 'application/json', **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b'null')
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:  # noqa
            return e.code, raw.decode()


def fn(path, body=None, uid=None, method='POST', headers=None):
    h = {'apikey': 'anon-test-key', **(headers or {})}
    if uid:
        h['Authorization'] = 'Bearer ' + tok(uid)
    return http(method, f'{SB}/functions/v1/pagamentos{path}', body, h)


def mock(cmd, body=None):
    return http('POST', f'{MP}/__mock/{cmd}', body or {})[1]


def wait(cond, timeout=10.0):
    t = time.time()
    while time.time() - t < timeout:
        v = cond()
        if v:
            return v
        time.sleep(0.15)
    return cond()


def future(days):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).replace(hour=15, minute=0, second=0, microsecond=0)


def new_exp(price, days=30, capacity=6, guide=GUIDE, title='E2E'):
    return q1("""insert into public.expeditions (guide_id, guide_name, trail_id, trail_name, title, start_date, capacity, available_spots, price, status)
                 values (%s, 'Gabriel Guia', 10, 'Pico do Itacolomi', %s, %s, %s, %s, %s, 'active') returning id""",
              guide, title, future(days), capacity, capacity, price)


def to_past(exp_id, days=10):
    q('alter table public.expeditions disable trigger expeditions_guard_update')
    q("update public.expeditions set start_date = now() - make_interval(days => %s) where id = %s", days, exp_id)
    q('alter table public.expeditions enable trigger expeditions_guard_update')
    q("update billing.payouts set scheduled_for = now() - interval '1 minute' where expedition_id = %s and status in ('scheduled','blocked')", exp_id)


def routine():
    q("delete from billing.routine_runs")
    return fn('/rotina', {})[1]


def charge_of(enr):
    return q('select id, status, refund_status, mp_order_id from billing.charges where enrollment_id = %s order by id desc limit 1', enr)[0]


def mp_order(order_id):
    return mock('state')['orders'][order_id]


def signed(order_id, secret=SECRET):
    ts, rid = str(int(time.time())), str(uuid.uuid4())
    v1 = hmac.new(secret.encode(), f'id:{order_id.lower()};request-id:{rid};ts:{ts};'.encode(), hashlib.sha256).hexdigest()
    return {'x-signature': f'ts={ts},v1={v1}', 'x-request-id': rid}


def paid_checkout(uid, exp, spots=1):
    """Reserva paga pelo caminho real: PIX gerado e pago no Mercado Pago simulado (notificação assinada)."""
    st, r = fn('/checkout', {'expeditionId': exp, 'spots': spots}, uid=uid)
    assert r.get('ok'), r
    mock('pay', {'id': charge_of(r['enrollmentId'])[3]})
    assert wait(lambda: charge_of(r['enrollmentId'])[1] == 'paid'), charge_of(r['enrollmentId'])
    return r


# ── preparação
mock('reset')
mock('config', {'autopay_delay': None})
q('alter table public.enrollments disable trigger user'); q('alter table public.expeditions disable trigger user')
q('delete from billing.disputes; delete from billing.charges; delete from billing.payouts; delete from billing.webhook_events;'
  'delete from billing.routine_runs; delete from billing.audit_log;')
q('delete from public.enrollments where expedition_id > 3'); q('delete from public.expeditions where id > 3')
q('alter table public.enrollments enable trigger user'); q('alter table public.expeditions enable trigger user')
q("update billing.settings set payments_enabled = true, payouts_enabled = true, mp_env = 'test', test_autopay = false, gateway_fee_percent = 0.99")
q("""insert into auth.users (id, email, raw_user_meta_data) values (%s, 'caio@example.com', '{"name":"Caio Teste"}'),
     (%s, 'g2@example.com', '{}'), (%s, 'financeiro@trekko.com.br', '{"name":"Conta do Trekko"}') on conflict do nothing""", CAIO, GUIDE2, DONO)
q("delete from public.guide_pix_keys where user_id = %s", GUIDE2)
q("""update public.guide_pix_keys set pix_key_type = 'email', pix_key_value = 'gabriel@example.com', holder_name = 'Gabriel Guia',
     document_type = 'cpf', document_number = '11144477735', accepted_terms_at = now() where user_id = %s""", GUIDE)
q("select billing.aprovar_chave_pix(%s)", GUIDE)

# ═══ checkout ═══
exp = new_exp('150', title='Travessia E2E')
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 2})
check('sem login: 401', st == 401 and r['code'] == 'login', (st, r))
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 2}, uid=ANA)
check('checkout gera o PIX sem pedir CPF: QR, copia-e-cola e página do Mercado Pago', r['ok'] and r['pixPayload'].startswith('000201')
      and r['pixImage'] and 'mercadopago.com.br' in r['ticketUrl'] and r['amount'] == 300 and r['env'] == 'test', r)
ana_enr = r['enrollmentId']
s = mock('state')
o = list(s['orders'].values())[0]
p0 = o['transactions']['payments'][0]
check('order no Mercado Pago: PIX, valor em texto, 30 min, referência externa, e-mail de quem paga',
      o['total_amount'] == '300.00' and p0['payment_method'] == {'id': 'pix', 'type': 'bank_transfer', **{k: p0['payment_method'][k] for k in ('ticket_url', 'qr_code', 'qr_code_base64')}}
      and o['external_reference'] == f"trekko-enr-{ana_enr}-chg-{r['chargeId']}" and o['_payer'] == {'email': 'ana@example.com'}
      and 29 <= (dt.datetime.fromisoformat(p0['date_of_expiration']) - dt.datetime.now(dt.timezone.utc)).total_seconds() / 60 <= 30.1, o)
check('criação com chave de idempotência', any(x[0] == 'POST' and x[1] == '/v1/orders' and x[2] for x in s['log']), s['log'])
check('nenhum CPF guardado nem enviado', 'identification' not in json.dumps(o['_payer']) and
      q1("select count(*) from information_schema.tables where table_schema = 'billing' and table_name = 'customers'") == 0)
st, r2 = fn('/checkout', {'expeditionId': exp, 'spots': 2}, uid=ANA)
check('abrir de novo reaproveita o mesmo PIX (sem nova order)', r2['reused'] and r2['chargeId'] == r['chargeId'] and len(mock('state')['orders']) == 1, r2)
st, r3 = fn('/status', {'enrollmentId': ana_enr}, uid=BIA)
check('status de reserva alheia: não encontrado', r3.get('code') == 'not_found', r3)
st, r3 = fn('/status', {'enrollmentId': ana_enr}, uid=ANA)
check('status: aguardando pagamento, sem expor o id da order', r3['chargeStatus'] == 'pending' and 'mpOrderId' not in r3 and r3['ticketUrl'], r3)

# ═══ notificação e pagamento ═══
ana_order = charge_of(ana_enr)[3]
st, bad = http('POST', f'{SB}/functions/v1/pagamentos/webhook?data.id={ana_order.lower()}&type=order',
               {'type': 'order', 'action': 'order.processed', 'data': {'id': ana_order, 'status': 'processed'}},
               signed(ana_order, secret='segredo-errado'))
check('notificação com assinatura errada: 401 e nada muda', st == 401 and charge_of(ana_enr)[1] == 'pending', (st, bad))
st, bad = http('POST', f'{SB}/functions/v1/pagamentos/webhook?data.id={ana_order}&type=order',
               {'type': 'order', 'data': {'id': ana_order, 'status': 'processed'}})
check('notificação sem assinatura: 401', st == 401 and charge_of(ana_enr)[1] == 'pending', (st, bad))
st, fake = http('POST', f'{SB}/functions/v1/pagamentos/webhook?data.id={ana_order.lower()}&type=order',
                {'type': 'order', 'action': 'order.processed', 'data': {'id': ana_order, 'status': 'processed'}}, signed(ana_order))
time.sleep(1.0)
check('notificação válida, mas order ainda não paga na API: o corpo da notificação não confirma nada',
      st == 200 and charge_of(ana_enr)[1] == 'pending', (st, fake, charge_of(ana_enr)))
mock('pay', {'id': ana_order})
ok = wait(lambda: fn('/status', {'enrollmentId': ana_enr}, uid=ANA)[1].get('chargeStatus') == 'paid')
check('pagamento confirmado pela notificação do Mercado Pago: reserva confirmada', ok and
      q1('select status from public.enrollments where id=%s', ana_enr) == 'confirmed')
check('repasse agendado: 300 − 2,97 (0,99% PIX) − 12 (4%) = 285,03',
      float(q1("select net from billing.payouts where expedition_id=%s and status='scheduled'", exp)) == 285.03)

# ═══ cancelamento com reembolso ═══
st, r = fn('/cancelar', {'enrollmentId': ana_enr, 'reason': 'mudança de planos'}, uid=ANA)
check('cancelar com 30 dias: resposta com reembolso integral', r['ok'] and r['kind'] == 'refund' and 'R$ 300,00' in r['message'], r)
done = wait(lambda: charge_of(ana_enr)[2] == 'done')
check('reembolso total pedido ao Mercado Pago (sem corpo, chave fixa por order) e concluído', done and mp_order(ana_order)['status'] == 'refunded' and
      any(x[1] == f'/v1/orders/{ana_order}/refund' and x[2] == f'refund-{ana_order}' for x in mock('state')['log']), charge_of(ana_enr))
check('vagas devolvidas após o reembolso', q1('select available_spots from public.expeditions where id=%s', exp) == 6)

# ═══ PIX pendente cancelado ═══
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=ANA)
st, c = fn('/cancelar', {'enrollmentId': r['enrollmentId']}, uid=ANA)
oid = charge_of(r['enrollmentId'])[3]
check('cancelar PIX pendente cancela a order no Mercado Pago', c['kind'] == 'cancel' and mp_order(oid)['status'] == 'canceled' and
      wait(lambda: charge_of(r['enrollmentId'])[1] == 'cancelled'), (c, charge_of(r['enrollmentId'])))

# ═══ ambiente de teste: o Mercado Pago aprova sozinho ═══
q("select billing.aprovar_pix_de_teste(true)")
mock('config', {'autopay_delay': 1.0})
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=BIA)
oid = charge_of(r['enrollmentId'])[3]
check('teste: pagador "APRO" e aviso para a tela', r['testAutopay'] is True and mp_order(oid)['_payer'].get('first_name') == 'APRO', r)
ok = wait(lambda: fn('/status', {'enrollmentId': r['enrollmentId']}, uid=BIA)[1].get('enrollmentStatus') == 'confirmed')
check('teste: PIX aprovado pelo Mercado Pago em segundos e reserva confirmada', ok, charge_of(r['enrollmentId']))
q("select billing.aprovar_pix_de_teste(false)")
mock('config', {'autopay_delay': None})

# ═══ consulta ao Mercado Pago quando a notificação não chega ═══
mock('config', {'webhooks': False})
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=CAIO)
cchg = charge_of(r['enrollmentId'])
mock('pay_silent', {'id': cchg[3]})
st, r4 = fn('/status', {'enrollmentId': r['enrollmentId']}, uid=CAIO)
check('logo após gerar, o status não consulta o Mercado Pago a cada chamada', r4['chargeStatus'] == 'pending', r4)
q("update billing.charges set created_at = now() - interval '1 minute', last_polled_at = null where id = %s", cchg[0])
st, r4 = fn('/status', {'enrollmentId': r['enrollmentId']}, uid=CAIO)
check('sem notificação, a tela consulta a order e confirma o pagamento', r4['chargeStatus'] == 'paid' and r4['enrollmentStatus'] == 'confirmed', r4)
st, r = fn('/checkout', {'expeditionId': new_exp('70', title='Rotina consulta'), 'spots': 1}, uid=BIA)
bchg = charge_of(r['enrollmentId'])
mock('pay_silent', {'id': bchg[3]})
q("update billing.charges set created_at = now() - interval '3 minutes', last_polled_at = null where id = %s", bchg[0])
out = routine()
check('sem notificação e com a tela fechada, a rotina consulta e confirma', out['polls'] >= 1 and charge_of(r['enrollmentId'])[1] == 'paid' and
      q1('select status from public.enrollments where id=%s', r['enrollmentId']) == 'confirmed', out)
mock('config', {'webhooks': True})

# ═══ QR que chega depois (criação assíncrona) ═══
mock('config', {'async_qr': True})
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=ANA)
st, r5 = fn('/status', {'enrollmentId': r['enrollmentId']}, uid=ANA)
check('QR ausente na criação é buscado na consulta seguinte', r['ok'] and r['pixPayload'] is None and r5['pixPayload'] and r5['pixImage'], (r, r5))
mock('config', {'async_qr': False})
fn('/cancelar', {'enrollmentId': r['enrollmentId']}, uid=ANA)

# ═══ pago no último instante: o cancelamento vira reembolso ═══
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=ANA)
oid = charge_of(r['enrollmentId'])[3]
mock('pay_silent', {'id': oid})
st, c = fn('/cancelar', {'enrollmentId': r['enrollmentId']}, uid=ANA)
ok = wait(lambda: charge_of(r['enrollmentId'])[1:3] == ('paid', 'done'))
check('PIX pago enquanto a pessoa cancelava: o Mercado Pago recusa cancelar, a função vê o pagamento e reembolsa', ok and
      mp_order(oid)['status'] == 'refunded', (c, charge_of(r['enrollmentId'])))
st, mine = http('POST', f'{SB}/rest/v1/rpc/pay_reservation', {'p_enrollment_id': r['enrollmentId']},
                {'Authorization': 'Bearer ' + tok(ANA), 'apikey': 'anon-test-key'})
check('Minhas Reservas mostra "reembolsada"', mine['status'] == 'refunded', mine)

# ═══ guia cancela a expedição ═══
gexp = new_exp('120', title='Cancelada pelo guia E2E')
r1 = paid_checkout(ANA, gexp)
st, r2 = fn('/checkout', {'expeditionId': gexp, 'spots': 1}, uid=BIA)
st, g = fn('/guia/cancelar-expedicao', {'expeditionId': gexp, 'reason': 'previsão de tempestade'}, uid=ANA)
check('só o guia cancela a expedição', g['ok'] is False, g)
st, g = fn('/guia/cancelar-expedicao', {'expeditionId': gexp, 'reason': 'previsão de tempestade'}, uid=GUIDE)
check('guia cancela: 1 reembolso e o PIX pendente cancelado no Mercado Pago', g['ok'] and g['refunds'] == 1 and
      wait(lambda: charge_of(r1['enrollmentId'])[2] == 'done') and wait(lambda: charge_of(r2['enrollmentId'])[1] == 'cancelled') and
      mp_order(charge_of(r2['enrollmentId'])[3])['status'] == 'canceled', (g, charge_of(r1['enrollmentId']), charge_of(r2['enrollmentId'])))

# ═══ rotina: PIX vencido ═══
lexp = new_exp('80', capacity=1, title='Vaga única E2E')
st, r = fn('/checkout', {'expeditionId': lexp, 'spots': 1}, uid=CAIO)
loid = charge_of(r['enrollmentId'])[3]
q("update public.enrollments set hold_expires_at = now() - interval '1 minute' where id = %s", r['enrollmentId'])
out = routine()
check('rotina: PIX vencido é cancelado no Mercado Pago e a vaga volta', out.get('expired') == 1 and out.get('cancelled') == 1 and
      mp_order(loid)['status'] == 'canceled' and charge_of(r['enrollmentId'])[1] == 'expired' and
      q1('select available_spots from public.expeditions where id=%s', lexp) == 1, out)
out2 = fn('/rotina', {})[1]
check('rotina chamada duas vezes seguidas: a segunda é ignorada', out2.get('skipped') is True, out2)

# falha passageira ao cancelar: fica registrada e a rotina tenta de novo
st, r = fn('/checkout', {'expeditionId': lexp, 'spots': 1}, uid=CAIO)
mock('config', {'fail_cancel': 'internal_error'})
fn('/cancelar', {'enrollmentId': r['enrollmentId']}, uid=CAIO)
check('falha ao cancelar o PIX fica registrada', charge_of(r['enrollmentId'])[1] == 'cancelling' and
      'falha ao cancelar' in (q1('select status_detail from billing.charges where id=%s', charge_of(r['enrollmentId'])[0]) or ''))
mock('config', {'fail_cancel': None})
q("update billing.charges set last_delete_at = now() - interval '11 minutes' where id = %s", charge_of(r['enrollmentId'])[0])
out = routine()
check('rotina cancela de novo e conclui', charge_of(r['enrollmentId'])[1] == 'cancelled' and mp_order(charge_of(r['enrollmentId'])[3])['status'] == 'canceled', out)

# ═══ reembolsos: assíncrono e recusado ═══
rexp = new_exp('90', title='Reembolsos E2E')
ra = paid_checkout(BIA, rexp)
mock('config', {'refund_async': True})
fn('/cancelar', {'enrollmentId': ra['enrollmentId']}, uid=BIA)
check('reembolso em processamento no Mercado Pago', charge_of(ra['enrollmentId'])[2] == 'processing', charge_of(ra['enrollmentId']))
check('reembolso concluído pela notificação seguinte', wait(lambda: charge_of(ra['enrollmentId'])[2] == 'done'), charge_of(ra['enrollmentId']))
mock('config', {'refund_async': False})
rb = paid_checkout(CAIO, rexp)
mock('config', {'fail_refund': 'refund_period_exceeded'})
fn('/cancelar', {'enrollmentId': rb['enrollmentId']}, uid=CAIO)
rbc = charge_of(rb['enrollmentId'])
check('reembolso recusado de vez (prazo): falha registrada, sem novas tentativas', rbc[2] == 'failed' and
      q1('select refund_attempts from billing.charges where id=%s', rbc[0]) >= 6 and
      'refund_period_exceeded' in q1('select refund_error from billing.charges where id=%s', rbc[0]), rbc)
mock('config', {'fail_refund': None})
q("select billing.marcar_reembolso_manual(%s, 'PIX manual')", rb['enrollmentId'])

# ═══ repasse ao guia (liberado pela rotina, pago pelo Trekko) ═══
pexp = new_exp('200', title='Repasse E2E')
r1 = paid_checkout(ANA, pexp, 2)
r2 = paid_checkout(BIA, pexp, 1)
to_past(pexp)
out = routine()
pay_id = q1('select id from billing.payouts where expedition_id=%s order by id desc limit 1', pexp)
row = q('select status, net, pix_key, holder_name from billing.payouts where id=%s', pay_id)[0]
check('rotina libera o repasse: 600 − 5,94 (0,99% PIX) − 24 (4%) = 570,06 na chave do guia', row[0] == 'processing' and float(row[1]) == 570.06 and
      row[2] == 'gabriel@example.com' and out['payoutsToPay'] >= 1, (out, row))
check('a lista "repasses a pagar" traz o PIX a enviar', q1('select valor_pix from billing.repasses_a_pagar where id=%s', pay_id) is not None)
q("select billing.marcar_repasse_pago(%s, 'E2E E1823612020261209')", pay_id)
check('marcado como pago: concluído e titularidade confirmada', q1('select status from billing.payouts where id=%s', pay_id) == 'completed' and
      q1('select pix_key_verified from public.guide_pix_keys where user_id=%s', GUIDE))

# ═══ configuração errada ═══
q("update billing.settings set mp_env = 'production'")
n_orders = len(mock('state')['orders'])
st, r = fn('/checkout', {'expeditionId': new_exp('110', title='Ambiente E2E'), 'spots': 1}, uid=BIA)
check('banco em produção e função em teste: checkout recusado, nada criado no Mercado Pago', r['code'] == 'config' and
      len(mock('state')['orders']) == n_orders and q1("select count(*) from public.enrollments where user_id=%s and status='pending_payment'", BIA) == 0, r)
q("update billing.settings set mp_env = 'test'")
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=DONO)
check('e-mail do pagador igual ao da conta do Trekko: mensagem clara, vaga liberada', r['ok'] is False and 'própria conta do Trekko' in r['error'] and
      q1("select count(*) from public.enrollments where user_id=%s and status<>'cancelled'", DONO) == 0, r)

# ═══ notificações de outros tópicos e orders alheias ═══
st, x = http('POST', f'{SB}/functions/v1/pagamentos/webhook?data.id=12345&type=payment', {'type': 'payment', 'action': 'payment.created', 'data': {'id': '12345'}}, signed('12345'))
check('notificação de outro tópico: só registrada', st == 200 and q1("select count(*) from billing.webhook_events where event = 'payment'") == 1, (st, x))
st, x = http('POST', f'{SB}/functions/v1/pagamentos/webhook?data.id=ord01naoexiste000000000000&type=order', {'type': 'order', 'data': {'id': 'ORD01NAOEXISTE'}},
             signed('ORD01NAOEXISTE000000000000'))
check('notificação de order que não existe na conta: 200 e nada muda', st == 200, (st, x))

# ═══ saúde ═══
st, h = fn('/saude', method='GET')
check('saúde: Mercado Pago acessível (conta MLB), segredos configurados, sem dados pessoais', h['ok'] and h['mercadopago']['reachable'] and
      h['mercadopago']['siteId'] == 'MLB' and h['configured'] == {'accessToken': True, 'webhookSecret': True} and
      'financeiro@' not in json.dumps(h) and 'gabriel' not in json.dumps(h), h)

# ═══ estado final ═══
st, res = http('POST', f'{SB}/rest/v1/rpc/pay_my_reservations', {}, {'Authorization': 'Bearer ' + tok(ANA), 'apikey': 'anon-test-key'})
kinds = sorted({x['status'] for x in res})
check('Minhas Reservas mostra os estados reais', {'refunded', 'completed'} <= set(kinds), kinds)
bad = q('''select id, capacity, available_spots, capacity - coalesce((select sum(spots) from public.enrollments en
           where en.expedition_id = e.id and en.status <> 'cancelled'), 0) from public.expeditions e where id > 3''')
bad = [b for b in bad if b[2] != b[3]]
check('invariante de vagas em todas as expedições', not bad, bad)
errs = [w for w in mock('state')['webhooks_sent'] if w[2] != 200]
check('todas as notificações do Mercado Pago foram aceitas (200)', not errs, errs)
paid_orders = [o for o in mock('state')['orders'].values() if o['status'] in ('processed', 'refunded')]
known = {r[0] for r in q('select mp_order_id from billing.charges where mp_order_id is not null')}
check('toda order paga no Mercado Pago está no banco do Trekko', all(o['id'] in known for o in paid_orders))

ok = sum(1 for _, c in results if c)
print(f'\n{ok}/{len(results)} testes passaram')
sys.exit(0 if ok == len(results) else 1)
