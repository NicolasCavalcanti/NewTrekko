"""Teste de ponta a ponta da função "pagamentos": site → função → banco local ← webhooks/validação do Asaas simulado.
Precisa de: Postgres local (54329) com a 004, fake_supabase (54321), mock_asaas (54340) e a função (54330)."""
import base64
import datetime as dt
import json
import sys
import time
import urllib.request

import psycopg

SB = 'http://127.0.0.1:54321'
ASAAS = 'http://127.0.0.1:54340'
DSN = 'host=/tmp/pgt port=54329 user=postgres dbname=trekko'
GUIDE = 'aaaaaaaa-0000-0000-0000-000000000001'
ANA = 'bbbbbbbb-0000-0000-0000-000000000002'
BIA = 'cccccccc-0000-0000-0000-000000000003'
CAIO = 'dddddddd-0000-0000-0000-000000000004'
GUIDE2 = 'eeeeeeee-0000-0000-0000-000000000005'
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
    return b({'alg': 'HS256'}) + '.' + b({'sub': uid, 'role': 'authenticated', 'email': uid[:4] + '@example.com', 'exp': 9999999999}) + '.x'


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
    return http('POST', f'{ASAAS}/__mock/{cmd}', body or {})[1]


def wait(cond, timeout=8.0):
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
    return q('select id, status, refund_status, asaas_payment_id from billing.charges where enrollment_id = %s order by id desc limit 1', enr)[0]


# ── preparação
mock('reset')
q('alter table public.enrollments disable trigger user'); q('alter table public.expeditions disable trigger user')
q('delete from billing.disputes; delete from billing.charges; delete from billing.payouts; delete from billing.webhook_events;'
  'delete from billing.validations; delete from billing.manual_withdrawals; delete from billing.customers; delete from billing.routine_runs; delete from billing.audit_log;')
q('delete from public.enrollments where expedition_id > 3'); q('delete from public.expeditions where id > 3')
q('alter table public.enrollments enable trigger user'); q('alter table public.expeditions enable trigger user')
q("update billing.settings set payments_enabled = true, payouts_enabled = true, asaas_env = 'sandbox'")
q("insert into auth.users (id, email, raw_user_meta_data) values (%s, 'caio@example.com', '{\"name\":\"Caio Teste\"}'), (%s, 'g2@example.com', '{}') on conflict do nothing", CAIO, GUIDE2)
q("delete from public.guide_pix_keys where user_id = %s", GUIDE2)
q("""update public.guide_pix_keys set pix_key_type = 'email', pix_key_value = 'gabriel@example.com', holder_name = 'Gabriel Guia',
     document_type = 'cpf', document_number = '11144477735', accepted_terms_at = now() where user_id = %s""", GUIDE)
q("select billing.aprovar_chave_pix(%s)", GUIDE)

# ═══ checkout ═══
exp = new_exp('150', title='Travessia E2E')
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 2})
check('sem login: 401', st == 401 and r['code'] == 'login', (st, r))
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 2}, uid=ANA)
check('primeira compra sem CPF: pede CPF e não segura vaga', r['code'] == 'need_cpf' and q1('select available_spots from public.expeditions where id=%s', exp) == 6, r)
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 2, 'cpf': '123.456.789-00', 'name': 'Ana Viajante'}, uid=ANA)
check('CPF inválido é recusado antes do Asaas', r['code'] == 'cpf', r)
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 2, 'cpf': '529.982.247-25', 'name': 'Ana Viajante'}, uid=ANA)
check('checkout gera PIX com QR, copia-e-cola e link da fatura', r['ok'] and r['pixPayload'] and r['pixImage'] and r['invoiceUrl'] and r['amount'] == 300, r)
ana_enr = r['enrollmentId']
s = mock('state')
cust = list(s['customers'].values())[0]
pay = list(s['payments'].values())[0]
check('cliente no Asaas: CPF, nome, sem notificações do Asaas, ligado ao usuário', cust['cpfCnpj'] == '52998224725' and
      cust['notificationDisabled'] is True and cust['externalReference'] == ANA and cust['name'] == 'Ana Viajante', cust)
check('cobrança no Asaas: PIX, valor, vencimento amanhã, referência externa', pay['billingType'] == 'PIX' and pay['value'] == 300 and
      pay['externalReference'].startswith('trekko-enr-') and pay['dueDate'] == str((dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date() + dt.timedelta(days=1))), pay)
check('CPF não fica guardado no banco do Trekko (só os 4 últimos dígitos)',
      q1('select doc_last4 from billing.customers where user_id=%s', ANA) == '4725' and
      q1("select count(*) from billing.customers where doc_last4 = '52998224725'") == 0)
st, r2 = fn('/checkout', {'expeditionId': exp, 'spots': 2}, uid=ANA)
check('abrir de novo reaproveita o mesmo PIX (sem nova cobrança)', r2['reused'] and r2['chargeId'] == r['chargeId'] and len(mock('state')['payments']) == 1, r2)
st, r3 = fn('/status', {'enrollmentId': ana_enr}, uid=BIA)
check('status de reserva alheia: não encontrado', r3.get('code') == 'not_found', r3)
st, r3 = fn('/status', {'enrollmentId': ana_enr}, uid=ANA)
check('status: aguardando pagamento, sem expor o id do Asaas', r3['chargeStatus'] == 'pending' and 'asaasPaymentId' not in r3, r3)

# ═══ pagamento e webhook ═══
st, bad = http('POST', f'{SB}/functions/v1/pagamentos/webhook', {'id': 'evt_falso', 'event': 'PAYMENT_RECEIVED', 'payment': {'id': pay['id']}},
               {'asaas-access-token': 'token-errado'})
check('webhook com token errado: 401 e nada muda', st == 401 and charge_of(ana_enr)[1] == 'pending', (st, bad))
mock('pay', {'id': pay['id']})
ok = wait(lambda: fn('/status', {'enrollmentId': ana_enr}, uid=ANA)[1].get('chargeStatus') == 'paid')
check('pagamento confirmado pelo webhook: reserva confirmada', ok and q1('select status from public.enrollments where id=%s', ana_enr) == 'confirmed')
check('repasse agendado: 300 − 0,99 − 12 = 287,01', float(q1("select net from billing.payouts where expedition_id=%s and status='scheduled'", exp)) == 287.01)

# ═══ cancelamento com reembolso (com validação de estorno) ═══
st, r = fn('/cancelar', {'enrollmentId': ana_enr, 'reason': 'mudança de planos'}, uid=ANA)
check('cancelar com 30 dias: resposta com reembolso integral', r['ok'] and r['kind'] == 'refund' and 'R$ 300,00' in r['message'], r)
done = wait(lambda: charge_of(ana_enr)[2] == 'done')
v = mock('state')['validations']
check('estorno validado pelo Trekko e concluído pelo Asaas', done and any(x[0] == 'PIX_REFUND' and x[2]['status'] == 'APPROVED' for x in v), (charge_of(ana_enr), v))
check('vagas devolvidas após o reembolso', q1('select available_spots from public.expeditions where id=%s', exp) == 6)

# ═══ PIX pendente cancelado ═══
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=ANA)
st, c = fn('/cancelar', {'enrollmentId': r['enrollmentId']}, uid=ANA)
pid = charge_of(r['enrollmentId'])[3]
check('cancelar PIX pendente remove a cobrança no Asaas', c['kind'] == 'delete' and mock('state')['payments'][pid]['deleted'] and
      wait(lambda: charge_of(r['enrollmentId'])[1] == 'cancelled'), (c, charge_of(r['enrollmentId'])))

# ═══ simulação do sandbox ═══
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1}, uid=ANA)
st, s1 = fn('/sandbox/pagar', {'enrollmentId': r['enrollmentId']}, uid=BIA)
check('sandbox: não paga reserva de outra pessoa', s1['ok'] is False, s1)
st, s1 = fn('/sandbox/pagar', {'enrollmentId': r['enrollmentId']}, uid=ANA)
check('sandbox: "simular pagamento" confirma na hora', s1['ok'] and charge_of(r['enrollmentId'])[1] == 'paid', (s1, charge_of(r['enrollmentId'])))
sandbox_enr = r['enrollmentId']

# ═══ consulta ao Asaas quando o webhook não chega ═══
st, r = fn('/checkout', {'expeditionId': exp, 'spots': 1, 'cpf': '11144477735', 'name': 'Bia Viajante'}, uid=BIA)
bchg = charge_of(r['enrollmentId'])
mock('receive_silent', {'id': bchg[3]})
st, r4 = fn('/status', {'enrollmentId': r['enrollmentId']}, uid=BIA)
check('logo após gerar, o status não consulta o Asaas a cada chamada', r4['chargeStatus'] == 'pending', r4)
q("update billing.charges set created_at = now() - interval '1 minute', last_polled_at = null where id = %s", bchg[0])
st, r4 = fn('/status', {'enrollmentId': r['enrollmentId']}, uid=BIA)
check('sem webhook, o status consulta o Asaas e confirma o pagamento', r4['chargeStatus'] == 'paid' and r4['enrollmentStatus'] == 'confirmed', r4)

# ═══ guia cancela a expedição ═══
gexp = new_exp('120', title='Cancelada pelo guia E2E')
st, r1 = fn('/checkout', {'expeditionId': gexp, 'spots': 1}, uid=ANA)
fn('/sandbox/pagar', {'enrollmentId': r1['enrollmentId']}, uid=ANA)
st, r2 = fn('/checkout', {'expeditionId': gexp, 'spots': 1}, uid=BIA)
st, g = fn('/guia/cancelar-expedicao', {'expeditionId': gexp, 'reason': 'previsão de tempestade'}, uid=ANA)
check('só o guia cancela a expedição', g['ok'] is False, g)
st, g = fn('/guia/cancelar-expedicao', {'expeditionId': gexp, 'reason': 'previsão de tempestade'}, uid=GUIDE)
check('guia cancela: 1 reembolso e PIX pendente removido', g['ok'] and g['refunds'] == 1 and
      wait(lambda: charge_of(r1['enrollmentId'])[2] == 'done') and wait(lambda: charge_of(r2['enrollmentId'])[1] == 'cancelled'),
      (g, charge_of(r1['enrollmentId']), charge_of(r2['enrollmentId'])))

# ═══ rotina: PIX vencido e pagamento atrasado ═══
lexp = new_exp('80', capacity=1, title='Vaga única E2E')
st, r = fn('/checkout', {'expeditionId': lexp, 'spots': 1}, uid=ANA)
lpid = charge_of(r['enrollmentId'])[3]
q("update public.enrollments set hold_expires_at = now() - interval '1 minute' where id = %s", r['enrollmentId'])
out = routine()
check('rotina: PIX vencido é removido do Asaas e a vaga volta', out.get('expired') == 1 and out.get('deleted') == 1 and
      mock('state')['payments'][lpid]['deleted'] and q1('select available_spots from public.expeditions where id=%s', lexp) == 1, out)
out2 = fn('/rotina', {})[1]
check('rotina chamada duas vezes seguidas: a segunda é ignorada', out2.get('skipped') is True, out2)

# ═══ repasse ao guia ═══
pexp = new_exp('200', title='Repasse E2E')
st, r1 = fn('/checkout', {'expeditionId': pexp, 'spots': 2}, uid=ANA); fn('/sandbox/pagar', {'enrollmentId': r1['enrollmentId']}, uid=ANA)
st, r2 = fn('/checkout', {'expeditionId': pexp, 'spots': 1}, uid=BIA); fn('/sandbox/pagar', {'enrollmentId': r2['enrollmentId']}, uid=BIA)
to_past(pexp)
out = routine()
pay_id = q1('select id from billing.payouts where expedition_id=%s order by id desc limit 1', pexp)
done = wait(lambda: q1('select status from billing.payouts where id=%s', pay_id) == 'completed')
t = [x for x in mock('state')['transfers'].values() if x['externalReference'] == q1('select external_reference from billing.payouts where id=%s', pay_id)]
check('rotina paga o guia: 600 − 1,98 (2 PIX no Asaas) − 24 (4%) = 574,02 por PIX na chave dele', done and t and t[0]['value'] == 574.02 and
      t[0]['bankAccount']['pixAddressKey'] == 'gabriel@example.com', (out, t, q('select status, status_detail from billing.payouts where id=%s', pay_id)))
check('transferência validada pelo Trekko antes de sair', any(x[0] == 'TRANSFER' and x[2]['status'] == 'APPROVED' for x in mock('state')['validations']))
check('titularidade da chave confirmada pelo repasse', q1('select pix_key_verified from public.guide_pix_keys where user_id=%s', GUIDE))

# chave de outra pessoa: validação recusa
q("insert into public.guide_pix_keys (user_id, pix_key_type, pix_key_value, holder_name, document_type, document_number, accepted_terms_at) values (%s, 'email', 'gabriel@example.com', 'Guia Dois', 'cpf', '52998224725', now())", GUIDE2)
q("select billing.aprovar_chave_pix(%s)", GUIDE2)
xexp = new_exp('100', guide=GUIDE2, title='Chave alheia E2E')
st, r = fn('/checkout', {'expeditionId': xexp, 'spots': 1}, uid=ANA); fn('/sandbox/pagar', {'enrollmentId': r['enrollmentId']}, uid=ANA)
to_past(xexp)
routine()
xp = q1('select id from billing.payouts where expedition_id=%s', xexp)
failed = wait(lambda: q1('select status from billing.payouts where id=%s', xp) == 'failed')
check('chave PIX de outro CPF: transferência recusada, repasse falha, chave volta para análise', failed and
      q1('select pix_key_status from public.guide_pix_keys where user_id=%s', GUIDE2) == 'inactive' and
      'não pertence' in (q1('select status_detail from billing.payouts where id=%s', xp) or ''), q('select status, status_detail from billing.payouts where id=%s', xp))

# celular com +55
q("update public.guide_pix_keys set pix_key_type = 'phone', pix_key_value = '47996515839' where user_id = %s", GUIDE2)
q("select billing.aprovar_chave_pix(%s, 'chave corrigida')", GUIDE2)
mock('config', {'phone_plus55': True})
out = routine()
newp = q1("select id from billing.payouts where expedition_id=%s order by id desc limit 1", xexp)
ok = wait(lambda: q1('select status from billing.payouts where id=%s', newp) == 'completed')
check('chave celular: se o Asaas pedir +55, a função reenvia e o repasse sai', ok, (out, q('select id, status, status_detail from billing.payouts where expedition_id=%s', xexp)))
mock('config', {'phone_plus55': False})

# falha no Asaas ao transferir
fexp = new_exp('100', title='Sem saldo E2E')
st, r = fn('/checkout', {'expeditionId': fexp, 'spots': 1}, uid=ANA); fn('/sandbox/pagar', {'enrollmentId': r['enrollmentId']}, uid=ANA)
to_past(fexp)
mock('config', {'fail_transfer': True})
routine()
check('Asaas recusa a transferência (ex.: saldo): repasse marcado como falho com o motivo',
      q1("select status from billing.payouts where expedition_id=%s order by id desc limit 1", fexp) == 'failed' and
      'Saldo' in q1("select status_detail from billing.payouts where expedition_id=%s order by id desc limit 1", fexp))
mock('config', {'fail_transfer': False})

# ═══ validação: token e operações estranhas ═══
st, v = http('POST', f'{SB}/functions/v1/pagamentos/validacao-saque', {'type': 'TRANSFER', 'transfer': {'id': 'x', 'value': 10}},
             {'asaas-access-token': 'errado'})
check('validação com token errado: recusada', st == 401 and v['status'] == 'REFUSED', (st, v))
st, v = http('POST', f'{SB}/functions/v1/pagamentos/validacao-saque', {'type': 'TRANSFER', 'transfer': {'id': 'x', 'value': 10, 'bankAccount': {}}},
             {'asaas-access-token': 'webhook-token-de-teste-com-mais-de-32-caracteres'})
check('validação: transferência que o Trekko não pediu é recusada', v['status'] == 'REFUSED', v)

# ═══ configuração errada: banco e função em ambientes diferentes ═══
q("update billing.settings set asaas_env = 'production'")
n_pay = len(mock('state')['payments'])
aexp = new_exp('110', title='Ambiente E2E')
st, r = fn('/checkout', {'expeditionId': aexp, 'spots': 1}, uid=BIA)
check('banco em produção e função no sandbox: checkout recusado, nada criado no Asaas nem reservado',
      r.get('code') == 'config' and len(mock('state')['payments']) == n_pay and
      q1('select count(*) from public.enrollments where expedition_id=%s', aexp) == 0, r)
q("update billing.settings set asaas_env = 'sandbox'")

# ═══ saúde ═══
st, h = fn('/saude', method='GET')
check('saúde: Asaas acessível, webhook ativo, sem dados pessoais', h['ok'] and h['asaas']['reachable'] and h['asaas']['webhook']['enabled'] and
      'gabriel' not in json.dumps(h) and 'cpf' not in json.dumps(h).lower(), h)

# ═══ Minhas Reservas e painel do guia depois de tudo ═══
st, res = http('POST', f'{SB}/rest/v1/rpc/pay_my_reservations', {}, {'Authorization': 'Bearer ' + tok(ANA), 'apikey': 'anon-test-key'})
kinds = sorted({x['status'] for x in res})
check('Minhas Reservas mostra os estados reais', {'refunded', 'paid', 'completed'} <= set(kinds), kinds)
bad = q('''select id, capacity, available_spots, capacity - coalesce((select sum(spots) from public.enrollments en
           where en.expedition_id = e.id and en.status <> 'cancelled'), 0) from public.expeditions e where id > 3''')
bad = [b for b in bad if b[2] != b[3]]
check('invariante de vagas em todas as expedições', not bad, bad)
st, wh = http('POST', f'{ASAAS}/__mock/state', {})
errs = [w for w in wh['webhooks_sent'] if w[2] != 200]
check('todos os webhooks enviados ao Trekko foram aceitos (200)', not errs, errs)

ok = sum(1 for _, c in results if c)
print(f'\n{ok}/{len(results)} testes passaram')
sys.exit(0 if ok == len(results) else 1)
