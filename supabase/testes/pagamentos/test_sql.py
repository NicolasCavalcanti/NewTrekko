"""Testes da migração 004 no Postgres local, imitando o PostgREST (papel + request.jwt.claims por chamada).
Uso: python3 tests/test_sql.py   (o banco 'trekko' precisa estar com 00–03 + 004 aplicados)"""
import json
import os
import sys
import uuid
import datetime as dt
import psycopg

DSN = 'host=/tmp/pgt port=54329 user=postgres dbname=trekko'
GUIDE = 'aaaaaaaa-0000-0000-0000-000000000001'
ANA = 'bbbbbbbb-0000-0000-0000-000000000002'
BIA = 'cccccccc-0000-0000-0000-000000000003'
CAIO = 'dddddddd-0000-0000-0000-000000000004'
GUIDE2 = 'eeeeeeee-0000-0000-0000-000000000005'
results = []


def check(name, cond, detail=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  — {detail}'))


conn = psycopg.connect(DSN, autocommit=True)


def q(sql, *args):
    with conn.cursor() as cur:
        cur.execute(sql, args)
        try:
            return cur.fetchall()
        except psycopg.ProgrammingError:
            return None


def q1(sql, *args):
    r = q(sql, *args)
    return r[0][0] if r else None


def call(role, uid, fn, **kw):
    """Chama public.fn(nome => valor) como o PostgREST faria. role: anon | authenticated | service_role | sql"""
    args = ', '.join(f'{k} => %s' for k in kw)
    with conn.transaction():
        with conn.cursor() as cur:
            if role != 'sql':
                claims = {'role': role}
                if uid:
                    claims['sub'] = uid
                cur.execute(f'set local role {role}')
                cur.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))
            cur.execute(f'select public.{fn}({args})', list(kw.values()))
            return cur.fetchone()[0]


def try_call(role, uid, fn, **kw):
    try:
        return call(role, uid, fn, **kw), None
    except Exception as e:  # noqa
        return None, str(e).split('\n')[0]


def as_user(uid, sql, *args):
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute('set local role authenticated')
            cur.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps({'role': 'authenticated', 'sub': uid}),))
            cur.execute(sql, args)
            try:
                return cur.fetchall()
            except psycopg.ProgrammingError:
                return None


def try_user(uid, sql, *args):
    try:
        return as_user(uid, sql, *args), None
    except Exception as e:  # noqa
        return None, str(e).split('\n')[0]


def spots(exp_id):
    return q1('select available_spots from public.expeditions where id = %s', exp_id)


def future(days):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).replace(hour=15, minute=0, second=0, microsecond=0)


def new_exp(price, days=30, capacity=6, guide=GUIDE, title='Teste'):
    return q1("""insert into public.expeditions (guide_id, guide_name, trail_id, trail_name, title, start_date, capacity, available_spots, price, status)
                 values (%s, 'Gabriel Guia', 10, 'Pico do Itacolomi', %s, %s, %s, %s, %s, 'active') returning id""",
              guide, title, future(days), capacity, capacity, price)


def set_dates(exp_id, start, end=None):
    q('alter table public.expeditions disable trigger expeditions_guard_update')
    q('update public.expeditions set start_date = %s, end_date = %s where id = %s', start, end, exp_id)
    q('alter table public.expeditions enable trigger expeditions_guard_update')


def pay(charge_id, net=None, event=None):
    pid = q1('select asaas_payment_id from billing.charges where id = %s', charge_id)
    amount = float(q1('select amount from billing.charges where id = %s', charge_id))
    return call('service_role', None, 'svc_apply_payment_event', p_event_id=event or f'evt_{uuid.uuid4().hex[:12]}',
                p_event='PAYMENT_RECEIVED',
                p_payment=json.dumps({'id': pid, 'value': amount, 'netValue': net if net is not None else round(amount - 0.99, 2),
                                      'status': 'RECEIVED', 'billingType': 'PIX'}))


def checkout(uid, exp_id, n=1, name='Ana Viajante'):
    r = call('service_role', None, 'svc_checkout_prepare', p_user_id=uid, p_user_email=f'{uid[:4]}@ex.com', p_user_name=name,
             p_expedition_id=exp_id, p_spots=n)
    if r.get('ok') and not r.get('reuse'):
        pid = 'pay_' + uuid.uuid4().hex[:16]
        call('service_role', None, 'svc_checkout_attach', p_charge_id=r['chargeId'], p_asaas_payment_id=pid,
             p_invoice_url='https://sandbox.asaas.com/i/x', p_pix_payload='000201...', p_pix_image='iVBOR',
             p_pix_expires_at=future(1))
        r['asaasPaymentId'] = pid
    return r


# ── limpa dados de execuções anteriores (mantém o seed)
q('alter table public.enrollments disable trigger user')
q('alter table public.expeditions disable trigger user')
q('delete from billing.disputes; delete from billing.charges; delete from billing.payouts; delete from billing.webhook_events;'
  'delete from billing.validations; delete from billing.manual_withdrawals; delete from billing.customers; delete from billing.routine_runs;')
q('delete from public.enrollments where expedition_id > 3')
q('delete from public.expeditions where id > 3')
q('alter table public.enrollments enable trigger user')
q('alter table public.expeditions enable trigger user')
q("update billing.settings set payments_enabled = false, payouts_enabled = true, asaas_env = 'sandbox'")
q("insert into auth.users (id, email, raw_user_meta_data) values (%s, 'caio@example.com', '{}'), (%s, 'g2@example.com', '{}') on conflict do nothing", CAIO, GUIDE2)
q("delete from public.guide_pix_keys where user_id = %s", GUIDE2)
q("update public.guide_pix_keys set pix_key_status = 'pending', holder_name = null, document_number = null, document_type = null, accepted_terms_at = null where user_id = %s", GUIDE)

# ═══ 1. comportamento antigo do app ═══
free = new_exp(None, title='Gratuita')
paid = new_exp('120', title='Paga')
r = call('authenticated', ANA, 'enroll_in_expedition', p_expedition_id=free, p_user_id=ANA, p_user_name='Ana', p_user_email='a@x', p_spots=2)
check('gratuita: inscrição pela RPC antiga funciona', r['success'] and spots(free) == 4, r)
r = call('authenticated', ANA, 'enroll_in_expedition', p_expedition_id=free, p_user_id=ANA, p_user_name='Ana', p_user_email='a@x', p_spots=1)
check('gratuita: inscrição repetida é recusada', not r['success'] and 'já está inscrito' in r['error'], r)
r = call('authenticated', ANA, 'enroll_in_expedition', p_expedition_id=paid, p_user_id=ANA, p_user_name='Ana', p_user_email='a@x', p_spots=1)
check('paga: RPC antiga não confirma vaga sem PIX', not r['success'] and 'paga' in r['error'] and spots(paid) == 6, r)
_, err = try_user(ANA, "insert into public.enrollments (expedition_id, user_id, spots, status) values (%s, %s, 1, 'confirmed')", paid, ANA)
check('paga: inserção direta pela API é bloqueada', err and 'paga' in err, err)
_, err = try_user(BIA, "insert into public.enrollments (expedition_id, user_id, spots, status) values (%s, %s, 1, 'pending_payment')", free, BIA)
st = q1('select status from public.enrollments where expedition_id = %s and user_id = %s', free, BIA)
check('gratuita: inserção direta vira confirmed (não segura vaga como pendente)', err is None and st == 'confirmed', (err, st))
_, err = try_user(ANA, "update public.enrollments set spots = 1 where expedition_id = %s and user_id = %s", free, ANA)
check('inscrição não pode ser alterada pela API', q1('select spots from public.enrollments where expedition_id=%s and user_id=%s', free, ANA) == 2, err)
r = call('authenticated', BIA, 'cancel_enrollment', p_expedition_id=free, p_user_id=BIA)
check('gratuita: cancelar pela RPC antiga devolve a vaga', r['success'] and spots(free) == 4, (r, spots(free)))
# guia edita a expedição como o app faz (manda available_spots = capacity)
as_user(GUIDE, "update public.expeditions set title = 'Gratuita 2', capacity = 6, available_spots = 6 where id = %s", free)
check('editar expedição não zera as vagas reservadas (app mandava vagas = capacidade)', spots(free) == 4, spots(free))
as_user(GUIDE, 'update public.expeditions set capacity = 8, available_spots = 8 where id = %s', free)
check('aumentar a capacidade soma vagas', spots(free) == 6, spots(free))
_, err = try_user(GUIDE, 'update public.expeditions set capacity = 1, available_spots = 1 where id = %s', free)
check('capacidade menor que as vagas reservadas é recusada', err and 'capacidade' in err, err)
_, err = try_user(BIA, "update public.expeditions set title = 'hack' where id = %s", free)
check('outra pessoa não altera a expedição (RLS)', q1('select title from public.expeditions where id=%s', free) == 'Gratuita 2', err)
# seed: inscrição "confirmed" sem pagamento numa expedição paga (o bug do site) continua visível como confirmada
check('seed com o bug antigo segue intacto', q1('select status from public.enrollments where expedition_id = 3') == 'confirmed')
leg = q1("select id from public.enrollments where expedition_id = 3")
qq = call('authenticated', BIA, 'pay_cancel_quote', p_enrollment_id=leg)
check('inscrição antiga sem cobrança em expedição paga: prévia "free" (cancela pelo caminho antigo)', qq['kind'] == 'free', qq)

# ═══ 2. checkout ═══
r = checkout(ANA, paid)
check('pagamentos desligados: checkout recusado sem tocar nas vagas', r['code'] == 'disabled' and spots(paid) == 6, r)
check('configuração pública mostra desligado (anon)', call('anon', None, 'pay_public_settings')['enabled'] is False)
call('sql', None, 'pay_public_settings')
q("select billing.ativar_pagamentos(true)")
info = call('authenticated', ANA, 'pay_checkout_info', p_expedition_id=paid)
check('pay_checkout_info: ativo, pede CPF, prazo de reembolso', info['enabled'] and info['needCpf'] and info['unitPrice'] == 120 and info['daysUntilTrip'] == 30, info)
r = checkout(ANA, paid, 2)
check('checkout cria inscrição pendente e segura as vagas', r['ok'] and spots(paid) == 4 and
      q1('select status from public.enrollments where id=%s', r['enrollmentId']) == 'pending_payment' and r['amount'] == 240, r)
check('descrição e referência externa da cobrança', r['externalReference'].startswith('trekko-enr-') and 'Paga' in r['description'], r)
ana_enr, ana_chg = r['enrollmentId'], r['chargeId']
r2 = checkout(ANA, paid, 2)
check('segundo checkout reaproveita o PIX pendente', r2['ok'] and r2['reuse'] and r2['chargeId'] == ana_chg and spots(paid) == 4, r2)
st = call('service_role', None, 'svc_charge_status', p_user_id=ANA, p_enrollment_id=ana_enr)
check('status do PIX devolve QR e copia-e-cola', st['chargeStatus'] == 'pending' and st['pixPayload'] and st['pixImage'], st)
st = call('service_role', None, 'svc_charge_status', p_user_id=BIA, p_enrollment_id=ana_enr)
check('status do PIX de outra pessoa: não encontrado', st.get('code') == 'not_found', st)
check('guia não reserva a própria expedição', checkout(GUIDE, paid)['code'] == 'own')
check('expedição gratuita não gera PIX', checkout(BIA, free)['code'] == 'free')
check('vagas além do máximo por compra', checkout(BIA, paid, 11)['code'] == 'spots')
cheap = new_exp('2', title='Barata')
check('valor abaixo do mínimo do PIX', checkout(BIA, cheap)['code'] == 'min')
# O preço é texto livre: os mesmos casos são conferidos no site, em formularios.test.ts
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'precos.json'), encoding='utf-8') as f:
    precos = json.load(f)['casos']
lidos = [(t, v, q1('select billing.price_value(%s)', t)) for t, v in precos]
check('preço escrito à mão vale o que a página mostra', all((None if l is None else float(l)) == v for _, v, l in lidos), lidos)
r = call('authenticated', BIA, 'pay_checkout_info', p_expedition_id=new_exp('1.350', title='Com ponto'))
check('"1.350" vai para o checkout como mil trezentos e cinquenta', float(r['unitPrice']) == 1350, r)
r = checkout(BIA, paid, 5)
check('sem vagas suficientes: mensagem com as vagas que restam', r['code'] == 'full' and '4' in r['error'], r)
past = new_exp('50', days=-3, title='Passada')
check('expedição que já passou não aceita reserva', checkout(BIA, past)['code'] == 'past')
extra = [new_exp('60', title=f'Extra {i}') for i in range(3)]
for x in extra[:2]:
    checkout(CAIO, x)
checkout(CAIO, paid)
check('limite de PIX pendentes por pessoa', checkout(CAIO, extra[2])['code'] == 'too_many')
r, err = try_call('authenticated', ANA, 'svc_checkout_prepare', p_user_id=ANA, p_user_email='x', p_user_name='x', p_expedition_id=paid, p_spots=1)
check('usuário logado não chama funções do servidor (svc_)', err and 'permission denied' in err, err)
_, err = try_user(ANA, 'select count(*) from billing.charges')
check('usuário logado não lê o esquema billing', err and 'permission denied' in err, err)
r, err = try_call('anon', None, 'pay_my_reservations')
check('visitante não chama funções do usuário (pay_)', err and 'permission denied' in err, err)
_, err = try_user(ANA, 'delete from public.enrollments where id = %s', ana_enr)
check('reserva com cobrança não pode ser apagada pela API', err and 'pagamento' in err, err)
r = call('authenticated', ANA, 'cancel_enrollment', p_expedition_id=paid, p_user_id=ANA)
check('RPC antiga de cancelamento recusa reserva paga', not r['success'] and 'Minhas Reservas' in r['error'], r)

# ═══ 3. pagamento recebido ═══
evt = 'evt_ana_pago'
r = pay(ana_chg, net=239.01, event=evt)
check('webhook PAYMENT_RECEIVED confirma a reserva', r['action'] == 'none' and
      q1('select status from public.enrollments where id=%s', ana_enr) == 'confirmed', r)
r = pay(ana_chg, event=evt)
check('mesmo evento de novo é ignorado (idempotente)', r.get('duplicate') is True, r)
p = q('select status, gross, asaas_fees, platform_fee, net from billing.payouts where expedition_id=%s', paid)
check('repasse agendado: 240 − 0,99 (Asaas) − 9,60 (4%) = 229,41', p and p[0][0] == 'scheduled' and float(p[0][4]) == 229.41, p)
res = call('authenticated', ANA, 'pay_my_reservations')
mine = next(x for x in res if x['id'] == ana_enr)
check('Minhas Reservas: paga, pode cancelar com reembolso integral', mine['status'] == 'paid' and mine['canCancel'] and mine['refundIfCancel'] == 240, mine)
check('Minhas Reservas: ponto de encontro só para quem pagou', 'meetingPoint' in mine['expedition'])
gr = call('authenticated', GUIDE, 'pay_guide_reservations')
g = next(x for x in gr if x['id'] == ana_enr)
check('painel do guia: reserva paga, só o primeiro nome, líquido estimado', g['status'] == 'paid' and g['userName'] == 'Ana' and g['netAmount'] == 229.41, g)
st = call('authenticated', GUIDE, 'pay_guide_stats')
check('painel do guia: total em vendas e repasse pendente', st['totalEarnings'] == 240 and st['pendingPayouts'] == 229.41, st)
_, err = try_user(GUIDE, "update public.expeditions set start_date = start_date + interval '1 day' where id = %s", paid)
check('expedição com reserva paga não muda de data', err and 'data não pode mudar' in err, err)
_, err = try_user(GUIDE, "update public.expeditions set status = 'cancelled' where id = %s", paid)
check('expedição com reserva paga não é cancelada por fora', err and 'Remover' in err, err)
_, err = try_user(GUIDE, 'delete from public.expeditions where id = %s', paid)
check('expedição com reserva paga não é apagada', err and 'não pode ser apagada' in err, err)
_, err = try_user(GUIDE, "update public.expeditions set price = '130', notes = 'Levar lanterna' where id = %s", paid)
check('guia ainda edita preço e observações', err is None and q1('select price from public.expeditions where id=%s', paid) == '130', err)

# ═══ 4. cancelamentos do viajante ═══
r = call('service_role', None, 'svc_cancel_request', p_user_id=CAIO, p_enrollment_id=q1(
    'select id from public.enrollments where user_id=%s and expedition_id=%s and status<>%s', CAIO, paid, 'cancelled'), p_reason=None)
check('cancelar PIX pendente: manda remover no Asaas e devolve a vaga', r['kind'] == 'delete' and spots(paid) == 4, (r, spots(paid)))
call('service_role', None, 'svc_charge_deleted', p_charge_id=r['chargeId'], p_ok=True, p_error=None)
check('cobrança removida fica "cancelled"', q1('select status from billing.charges where id=%s', r['chargeId']) == 'cancelled')
quote = call('authenticated', ANA, 'pay_cancel_quote', p_enrollment_id=ana_enr)
check('prévia do cancelamento: reembolso integral', quote['kind'] == 'refund' and quote['refund'] == 240, quote)
r = call('service_role', None, 'svc_cancel_request', p_user_id=ANA, p_enrollment_id=ana_enr, p_reason='mudei de planos')
check('cancelar com 30 dias: reembolso integral pedido, vaga devolvida', r['kind'] == 'refund' and r['refundValue'] == 240 and spots(paid) == 6, (r, spots(paid)))
check('repasse cancelado quando não sobra nada', q1("select status from billing.payouts where expedition_id=%s order by id desc limit 1", paid) == 'cancelled')
b = call('service_role', None, 'svc_refund_begin', p_charge_id=ana_chg)
b2 = call('service_role', None, 'svc_refund_begin', p_charge_id=ana_chg)
check('reembolso só é enviado uma vez (trava)', b['ok'] and b['value'] == 240 and not b2['ok'], (b, b2))
call('service_role', None, 'svc_refund_mark', p_charge_id=ana_chg, p_ok=True, p_error=None, p_asaas_status='REFUND_IN_PROGRESS')
check('reembolso em andamento', q1('select refund_status from billing.charges where id=%s', ana_chg) == 'processing')
call('service_role', None, 'svc_apply_payment_event', p_event_id='evt_ana_refund', p_event='PAYMENT_REFUNDED',
     p_payment=json.dumps({'id': q1('select asaas_payment_id from billing.charges where id=%s', ana_chg)}))
mine = next(x for x in call('authenticated', ANA, 'pay_my_reservations') if x['id'] == ana_enr)
check('Minhas Reservas: reembolsada', mine['status'] == 'refunded', mine)
r = checkout(ANA, paid, 1)
check('depois de cancelar, a pessoa pode reservar de novo', r['ok'] and not r['reuse'], r)
pay(r['chargeId'])
near = new_exp('200', days=5, title='Em 5 dias')
rb = checkout(BIA, near)
pay(rb['chargeId'])
quote = call('authenticated', BIA, 'pay_cancel_quote', p_enrollment_id=rb['enrollmentId'])
check('prévia com menos de 7 dias: sem reembolso', quote['kind'] == 'no_refund' and quote['refund'] == 0, quote)
r = call('service_role', None, 'svc_cancel_request', p_user_id=BIA, p_enrollment_id=rb['enrollmentId'], p_reason=None)
check('cancelar com 5 dias: sem reembolso, vaga liberada, valor fica para o repasse', r['kind'] == 'retained' and spots(near) == 6 and
      float(q1('select net from billing.payouts where expedition_id=%s and status=%s', near, 'scheduled')) > 0, r)
mine = next(x for x in call('authenticated', BIA, 'pay_my_reservations') if x['id'] == rb['enrollmentId'])
check('Minhas Reservas: cancelada sem reembolso', mine['status'] == 'cancelled_no_refund', mine)
g = next(x for x in call('authenticated', GUIDE, 'pay_guide_reservations') if x['id'] == rb['enrollmentId'])
check('painel do guia: cancelada sem reembolso aparece como retida', g['status'] == 'retained', g)
# arrependimento (CDC art. 49), desligado por padrão
q("select billing.ativar_arrependimento(true)")
w5 = new_exp('200', days=5, title='Arrependimento')
rw = checkout(BIA, w5); pay(rw['chargeId'])
qw = call('authenticated', BIA, 'pay_cancel_quote', p_enrollment_id=rw['enrollmentId'])
r = call('service_role', None, 'svc_cancel_request', p_user_id=BIA, p_enrollment_id=rw['enrollmentId'], p_reason=None)
check('arrependimento ligado: pagou há pouco, faltam 5 dias → reembolso integral', qw['kind'] == 'refund' and r['kind'] == 'refund' and
      'CDC' in q1('select refund_reason from billing.charges where id=%s', rw['chargeId']), (qw, r))
w1 = new_exp('200', days=1, title='Amanhã')
rw = checkout(BIA, w1); pay(rw['chargeId'])
qw = call('authenticated', BIA, 'pay_cancel_quote', p_enrollment_id=rw['enrollmentId'])
check('arrependimento ligado, mas faltam menos de 48 h → sem reembolso', qw['kind'] == 'no_refund', qw)
q("update billing.charges set paid_at = now() - interval '8 days' where id = (select max(id) from billing.charges where status='paid' and user_id=%s and expedition_id=%s)", BIA, w5)
q("select billing.ativar_arrependimento(false)")
check('configuração pública informa o arrependimento', call('anon', None, 'pay_public_settings')['withdrawal']['enabled'] is False)
today = new_exp('80', days=0, title='Hoje')
rt = checkout(CAIO, today) if False else None
r = checkout(BIA, today)
pay(r['chargeId'])
r2 = call('service_role', None, 'svc_cancel_request', p_user_id=BIA, p_enrollment_id=r['enrollmentId'], p_reason=None)
check('no dia da expedição não dá para cancelar (só contestar)', r2.get('code') == 'started', r2)

# ═══ 5. PIX que expira e pagamento atrasado ═══
late = new_exp('90', capacity=1, title='Uma vaga')
rl = checkout(ANA, late)
q("update public.enrollments set hold_expires_at = now() - interval '1 minute' where id = %s", rl['enrollmentId'])
w = call('service_role', None, 'svc_due_work')
check('rotina: PIX vencido libera a vaga e entra na lista de remoção', spots(late) == 1 and
      any(d['chargeId'] == rl['chargeId'] for d in w['deletes']), (w, spots(late)))
r = pay(rl['chargeId'])
check('pagamento depois do prazo, com vaga: reserva volta a valer', r['action'] == 'none' and spots(late) == 0 and
      q1('select status from public.enrollments where id=%s', rl['enrollmentId']) == 'confirmed', r)
late2 = new_exp('90', capacity=1, title='Uma vaga 2')
ra = checkout(ANA, late2)
q("update public.enrollments set hold_expires_at = now() - interval '1 minute' where id = %s", ra['enrollmentId'])
call('service_role', None, 'svc_due_work')
rbia = checkout(BIA, late2)
r = pay(ra['chargeId'])
check('pagamento atrasado sem vaga: reembolso automático', r['action'] == 'refund' and r['refundValue'] == 90 and spots(late2) == 0, r)
rc = checkout(CAIO, late2) if False else None
r = call('service_role', None, 'svc_cancel_request', p_user_id=BIA, p_enrollment_id=rbia['enrollmentId'], p_reason=None)
r = pay(rbia['chargeId'])
check('pagamento de PIX que a pessoa cancelou: reembolso automático', r['action'] == 'refund', r)

# ═══ 6. guia cancela a expedição ═══
gc = new_exp('150', title='Cancelada pelo guia')
r1 = checkout(ANA, gc); pay(r1['chargeId'])
r2 = checkout(BIA, gc)
r3 = checkout(CAIO, gc) if q1("select count(*) from public.enrollments where user_id=%s and status='pending_payment' and hold_expires_at > now()", CAIO) < 3 else None
r = call('service_role', None, 'svc_guide_cancel_expedition', p_user_id=BIA, p_expedition_id=gc, p_reason='x')
check('só o guia da expedição pode cancelá-la', r.get('code') == 'not_found', r)
r = call('service_role', None, 'svc_guide_cancel_expedition', p_user_id=GUIDE, p_expedition_id=gc, p_reason='chuva forte')
check('guia cancela: reembolso para quem pagou, remoção do PIX pendente', len(r['refunds']) == 1 and r['refunds'][0]['value'] == 150 and
      len(r['deletes']) >= 1 and q1('select status from public.expeditions where id=%s', gc) == 'cancelled', r)
check('guia cancela: todas as inscrições canceladas e vagas devolvidas',
      q1("select count(*) from public.enrollments where expedition_id=%s and status<>'cancelled'", gc) == 0 and spots(gc) == 6)
mine = next(x for x in call('authenticated', ANA, 'pay_my_reservations') if x['id'] == r1['enrollmentId'])
check('Minhas Reservas: reembolso em andamento após cancelamento do guia', mine['status'] == 'refund_pending', mine)
# quem desistiu com menos de 7 dias também é reembolsado se o guia cancelar depois
r = call('service_role', None, 'svc_guide_cancel_expedition', p_user_id=GUIDE, p_expedition_id=near, p_reason='doença')
check('guia cancela depois de desistência sem reembolso: a pessoa recebe de volta', len(r['refunds']) == 1 and r['refunds'][0]['chargeId'] == rb['chargeId'], r)

# ═══ 7. repasse ao guia ═══
po = new_exp('300', title='Para repasse')
rp1 = checkout(ANA, po, 2); pay(rp1['chargeId'], net=599.01)
rp2 = checkout(CAIO, po, 1) if q1("select count(*) from public.enrollments where user_id=%s and status='pending_payment' and hold_expires_at > now()", CAIO) < 3 else checkout(BIA, po, 1)
pay(rp2['chargeId'], net=299.01)
set_dates(po, dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10))
q("update billing.payouts set scheduled_for = billing.contest_deadline(%s, null) where expedition_id = %s and status = 'scheduled'",
  dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10), po)
w = call('service_role', None, 'svc_due_work')
pst = q('select status, status_detail, net from billing.payouts where expedition_id=%s', po)
check('repasse vencido sem dados PIX completos fica retido com o motivo', pst[0][0] == 'blocked' and 'Complete' in pst[0][1] and float(pst[0][2]) == 862.02, pst)
r = call('authenticated', GUIDE, 'pay_guide_save_pix', p_document_type='cpf', p_document_number='111.444.777-35', p_pix_key_type='cpf',
         p_pix_key='111.444.777-36', p_holder_name='Gabriel Guia', p_accept_intermediation=True, p_accept_payout=True, p_accept_contestation=True)
check('chave CPF diferente do documento é recusada', r.get('code') == 'key_owner' or r.get('code') == 'key', r)
r = call('authenticated', GUIDE, 'pay_guide_save_pix', p_document_type='cpf', p_document_number='111.444.777-35', p_pix_key_type='random',
         p_pix_key='123e4567e89b12d3a456426614174000', p_holder_name='Gabriel Guia', p_accept_intermediation=True, p_accept_payout=True, p_accept_contestation=True)
check('chave aleatória sem hífens (como o app mandava) é recusada com explicação', r.get('code') == 'key' and '8-4-4-4-12' in r['error'], r)
r = call('authenticated', GUIDE, 'pay_guide_save_pix', p_document_type='cpf', p_document_number='111.444.777-35', p_pix_key_type='email',
         p_pix_key='Gabriel@Example.com', p_holder_name='Gabriel Guia', p_accept_intermediation=True, p_accept_payout=False, p_accept_contestation=True)
check('sem aceitar os três termos: recusado', r.get('code') == 'terms', r)
r = call('authenticated', GUIDE, 'pay_guide_save_pix', p_document_type='cpf', p_document_number='111.444.777-35', p_pix_key_type='email',
         p_pix_key='Gabriel@Example.com', p_holder_name='Gabriel Guia', p_accept_intermediation=True, p_accept_payout=True, p_accept_contestation=True)
v = call('authenticated', GUIDE, 'pay_guide_verification')
check('dados PIX salvos: pendentes de aprovação', r['ok'] and v['pixKeyStatus'] == 'pending' and v['pixKey'] == 'gabriel@example.com' and v['complete'], (r, v))
_, err = try_user(GUIDE, "update public.guide_pix_keys set pix_key_status = 'active', pix_key_verified = true where user_id = %s", GUIDE)
check('guia não se aprova sozinho', q1('select pix_key_status from public.guide_pix_keys where user_id=%s', GUIDE) == 'pending', err)
w = call('service_role', None, 'svc_due_work')
check('chave em análise: repasse continua retido', q1('select status_detail from billing.payouts where expedition_id=%s', po) == 'Chave PIX em análise pelo Trekko')
q("select billing.aprovar_chave_pix(%s, 'CADASTUR conferido')", GUIDE)
w = call('service_role', None, 'svc_due_work')
pid = q1('select id from billing.payouts where expedition_id=%s', po)
check('chave aprovada: repasse entra na fila', any(x['payoutId'] == pid for x in w['payouts']), w)
s1 = call('service_role', None, 'svc_payout_start', p_payout_id=pid)
s2 = call('service_role', None, 'svc_payout_start', p_payout_id=pid)
check('repasse inicia uma vez só, com chave e valor congelados (900 − 1,98 Asaas − 36 Trekko)', s1['ok'] and s1['value'] == 862.02 and s1['pixAddressKeyType'] == 'EMAIL'
      and s1['pixAddressKey'] == 'gabriel@example.com' and not s2['ok'], (s1, s2))
transfer = {'object': 'transfer', 'id': 'tra_001', 'value': 862.02, 'status': 'PENDING', 'externalReference': None,
            'bankAccount': {'cpfCnpj': '***.444.777-**', 'pixAddressKey': 'gabriel@example.com', 'ownerName': 'GABRIEL GUIA'}}
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': {**transfer, 'id': 'tra_000', 'value': 900}}))
check('validação: transferência com valor que não bate com nenhum repasse é recusada', v['status'] == 'REFUSED', v)
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': transfer}))
check('validação: transferência do repasse aprovada e associada', v == {'status': 'APPROVED'} and q1('select asaas_transfer_id from billing.payouts where id=%s', pid) == 'tra_001', v)
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': {**transfer, 'value': 900}}))
check('validação: mesma transferência com valor alterado é recusada e o repasse falha', v['status'] == 'REFUSED' and 'Valor' in v['refuseReason'] and
      q1('select status from billing.payouts where id=%s', pid) == 'failed', v)
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': {**transfer, 'id': 'tra_999'}}))
check('validação: segunda transferência para o mesmo repasse é recusada', v['status'] == 'REFUSED', v)
call('service_role', None, 'svc_apply_transfer_event', p_event_id='evt_tr_done', p_event='TRANSFER_DONE', p_transfer=json.dumps({**transfer, 'status': 'DONE', 'transferFee': 0}))
check('TRANSFER_DONE conclui o repasse e confirma a titularidade', q1('select status from billing.payouts where id=%s', pid) == 'completed' and
      q1('select ownership_confirmed_at is not null and pix_key_verified from public.guide_pix_keys where user_id=%s', GUIDE))
pays = call('authenticated', GUIDE, 'pay_guide_payouts')
x = next(p for p in pays if p['id'] == pid)
check('painel do guia: repasse concluído com bruto e líquido', x['status'] == 'completed' and x['grossAmount'] == 900 and x['netAmount'] == 862.02 and x['completedAt'], x)
g = next(x for x in call('authenticated', GUIDE, 'pay_guide_reservations') if x['id'] == rp1['enrollmentId'])
check('painel do guia: reserva repassada', g['status'] == 'paid_out', g)
st = call('authenticated', GUIDE, 'pay_guide_stats')
check('painel do guia: total recebido', st['completedPayouts'] >= 862.02, st)

# chave de outro dono: recusa e bloqueia a chave
q("insert into public.guide_pix_keys (user_id, pix_key_type, pix_key_value, holder_name, document_type, document_number, accepted_terms_at) values (%s, 'phone', '47996515839', 'Guia Dois', 'cpf', '52998224725', now())", GUIDE2)
q("select billing.aprovar_chave_pix(%s)", GUIDE2)
po2 = new_exp('100', guide=GUIDE2, title='Guia dois')
r = checkout(ANA, po2); pay(r['chargeId'])
set_dates(po2, dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10))
q("update billing.payouts set scheduled_for = now() - interval '1 hour' where expedition_id = %s", po2)
w = call('service_role', None, 'svc_due_work')
pid2 = q1('select id from billing.payouts where expedition_id=%s', po2)
s = call('service_role', None, 'svc_payout_start', p_payout_id=pid2)
check('chave celular sai no formato do Asaas', s['ok'] and s['pixAddressKeyType'] == 'PHONE' and s['pixAddressKey'] == '47996515839', s)
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': {
    'id': 'tra_002', 'value': s['value'], 'externalReference': s['externalReference'],
    'bankAccount': {'cpfCnpj': '***.111.222-**', 'pixAddressKey': '+5547996515839'}}}))
check('validação: chave de outro CPF é recusada, repasse falha e a chave volta para análise',
      v['status'] == 'REFUSED' and q1('select status from billing.payouts where id=%s', pid2) == 'failed' and
      q1('select pix_key_status from public.guide_pix_keys where user_id=%s', GUIDE2) == 'inactive', v)
q("select billing.aprovar_chave_pix(%s, 'chave corrigida')", GUIDE2)
w = call('service_role', None, 'svc_due_work')
newp = q('select id, status from billing.payouts where expedition_id=%s order by id', po2)
check('repasse que falhou volta para a fila depois de nova aprovação', newp[0][1] == 'cancelled' and newp[-1][1] == 'scheduled' and
      any(x['payoutId'] == newp[-1][0] for x in w['payouts']), (newp, w))

# ═══ 8. contestação ═══
dp = new_exp('250', title='Contestada')
rd1 = checkout(ANA, dp); pay(rd1['chargeId'])
rd2 = checkout(BIA, dp); pay(rd2['chargeId'])
r = call('authenticated', ANA, 'pay_contest_open', p_enrollment_id=rd1['enrollmentId'], p_reason='guide_no_show', p_description='O guia não apareceu no ponto de encontro.')
check('não dá para contestar antes da expedição', r.get('code') == 'window', r)
set_dates(dp, dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1))
q("update billing.payouts set scheduled_for = billing.contest_deadline(%s, null) where expedition_id = %s", dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1), dp)
mine = next(x for x in call('authenticated', ANA, 'pay_my_reservations') if x['id'] == rd1['enrollmentId'])
check('depois da expedição: pode contestar, não pode cancelar', mine['canContest'] and not mine['canCancel'] and mine['status'] == 'completed', mine)
r = call('authenticated', ANA, 'pay_contest_open', p_enrollment_id=rd1['enrollmentId'], p_reason='guide_no_show', p_description='curto')
check('relato curto é recusado', r.get('code') == 'description', r)
r = call('authenticated', ANA, 'pay_contest_open', p_enrollment_id=rd1['enrollmentId'], p_reason='guide_no_show', p_description='O guia não apareceu no ponto de encontro.')
check('contestação aberta suspende só aquela reserva no repasse', r['ok'] and float(q1("select gross from billing.payouts where expedition_id=%s and status='scheduled'", dp)) == 250, r)
r = call('authenticated', BIA, 'pay_contest_open', p_enrollment_id=rd1['enrollmentId'], p_reason='guide_no_show', p_description='tentando contestar a reserva dos outros')
check('ninguém contesta reserva de outra pessoa', r.get('code') == 'not_found', r)
g = next(x for x in call('authenticated', GUIDE, 'pay_guide_reservations') if x['id'] == rd1['enrollmentId'])
check('painel do guia: reserva em contestação', g['status'] == 'contested', g)
did = q1('select id from billing.disputes where enrollment_id=%s', rd1['enrollmentId'])
q("select billing.resolver_contestacao(%s, 'liberar', 'guia mandou fotos do grupo')", did)
check('contestação recusada: valor volta ao repasse', float(q1("select gross from billing.payouts where expedition_id=%s and status='scheduled'", dp)) == 500)
r = call('authenticated', BIA, 'pay_contest_open', p_enrollment_id=rd2['enrollmentId'], p_reason='expedition_not_completed', p_description='A travessia foi interrompida no primeiro dia.')
did2 = q1('select id from billing.disputes where enrollment_id=%s', rd2['enrollmentId'])
q("select billing.resolver_contestacao(%s, 'reembolsar', 'confirmado')", did2)
check('contestação aceita: reembolso integral pedido e fora do repasse',
      q1('select refund_status from billing.charges where id=%s', rd2['chargeId']) == 'requested' and
      float(q1("select gross from billing.payouts where expedition_id=%s and status='scheduled'", dp)) == 250)

# ═══ 9. validação de reembolso e saque manual ═══
pid_r = q1('select asaas_payment_id from billing.charges where id=%s', rd2['chargeId'])
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'PIX_REFUND', 'pixRefund': {'id': 'rf1', 'value': 250, 'payment': pid_r}}))
check('validação: reembolso pedido pelo Trekko é aprovado', v == {'status': 'APPROVED'}, v)
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'PIX_REFUND', 'pixRefund': {'id': 'rf2', 'value': 999, 'payment': pid_r}}))
check('validação: reembolso maior que o pedido é recusado', v['status'] == 'REFUSED', v)
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'PIX_REFUND', 'pixRefund': {'id': 'rf3', 'value': 10, 'payment': 'pay_desconhecido'}}))
check('validação: reembolso desconhecido é recusado', v['status'] == 'REFUSED', v)
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': {'id': 'tra_x', 'value': 1500.0, 'bankAccount': {}}}))
check('validação: saque não autorizado é recusado', v['status'] == 'REFUSED', v)
q("select billing.autorizar_saque_manual(1500, 15, 'retirada da taxa de dezembro')")
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': {'id': 'tra_y', 'value': 1500.0, 'bankAccount': {}}}))
v2 = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'TRANSFER', 'transfer': {'id': 'tra_z', 'value': 1500.0, 'bankAccount': {}}}))
check('saque manual autorizado passa uma vez só', v['status'] == 'APPROVED' and v2['status'] == 'REFUSED', (v, v2))
v = call('service_role', None, 'svc_validate_operation', p_payload=json.dumps({'type': 'BILL', 'bill': {'id': 'b1', 'value': 77}}))
check('validação: pagamento de boleto não autorizado é recusado', v['status'] == 'REFUSED', v)

# ═══ 9b. reembolso que o Asaas não conclui: o Trekko tira da fila e devolve à mão ═══
q("update billing.charges set created_at = created_at - interval '2 hours'")   # fora do limite de 10 PIX por hora
mr = new_exp('80', title='Reembolso manual')
rm = checkout(BIA, mr); pay(rm['chargeId'])
call('service_role', None, 'svc_cancel_request', p_user_id=BIA, p_enrollment_id=rm['enrollmentId'], p_reason=None)
try:
    q("select billing.marcar_reembolso_manual(%s, 'x')", rm['enrollmentId'])
    err = None
except Exception as e:  # noqa
    err = str(e)
check('reembolso ainda na fila automática não pode ser marcado à mão', err and 'espere o Asaas' in err, err)
call('service_role', None, 'svc_refund_begin', p_charge_id=rm['chargeId'])
call('service_role', None, 'svc_refund_mark', p_charge_id=rm['chargeId'], p_ok=False, p_error='Saldo insuficiente', p_asaas_status=None)
r = q1("select billing.marcar_reembolso_manual(%s, 'PIX manual E2E 123')", rm['enrollmentId'])
q("update billing.charges set refund_sent_at = now() - interval '2 hours' where id = %s", rm['chargeId'])
w = call('service_role', None, 'svc_due_work')
check('reembolso recusado pelo Asaas: marcado à mão e fora da fila automática',
      q1('select refund_status from billing.charges where id=%s', rm['chargeId']) == 'done' and
      not any(x['chargeId'] == rm['chargeId'] for x in w['refunds']), (r, w))

# ═══ 10. rotina, saúde e permissões ═══
r1 = call('service_role', None, 'svc_routine_begin')
r2 = call('service_role', None, 'svc_routine_begin')
check('rotina não roda duas vezes ao mesmo tempo', r1['ok'] and r2.get('skip'), (r1, r2))
h = call('service_role', None, 'svc_health')
check('saúde: contadores sem dados pessoais', 'pendingCharges' in h and h['paymentsEnabled'] is True and 'email' not in json.dumps(h), h)
fns = q("""select p.proname, has_function_privilege('authenticated', p.oid, 'execute'), has_function_privilege('anon', p.oid, 'execute'),
                  has_function_privilege('service_role', p.oid, 'execute')
             from pg_proc p join pg_namespace n on n.oid=p.pronamespace
            where n.nspname='public' and (p.proname like 'pay\\_%%' or p.proname like 'svc\\_%%')""")
bad = [f for f in fns if (f[0].startswith('svc_') and (f[1] or f[2] or not f[3])) or (f[0].startswith('pay_') and (not f[1] or (f[2] and f[0] != 'pay_public_settings')))]
check(f'permissões das {len(fns)} funções (svc_ só servidor, pay_ só logado)', not bad, bad)
bfn = q("""select p.proname from pg_proc p join pg_namespace n on n.oid=p.pronamespace
            where n.nspname='billing' and (has_function_privilege('authenticated', p.oid, 'execute') or has_function_privilege('anon', p.oid, 'execute'))""")
check('funções de administração não são chamáveis pela API', not bfn, bfn)
check('painéis de administração respondem', all(q1(f'select count(*) >= 0 from billing.{v}') for v in
      ['painel_chaves_pix', 'painel_contestacoes', 'painel_repasses', 'painel_cobrancas', 'painel_validacoes']))

bad = q('''select id, title, capacity, available_spots, capacity - coalesce((select sum(spots) from public.enrollments en
          where en.expedition_id = e.id and en.status <> 'cancelled'), 0) as esperado from public.expeditions e''')
bad = [b for b in bad if b[3] != b[4] and b[0] != 3]
check('invariante: vagas disponíveis = capacidade − inscrições ativas, em todas as expedições', not bad, bad)
ok = sum(1 for _, c in results if c)
print(f'\n{ok}/{len(results)} testes passaram')
sys.exit(0 if ok == len(results) else 1)
