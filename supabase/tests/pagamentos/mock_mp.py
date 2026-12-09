"""Mercado Pago de mentira (porta 54340) — imita a API Orders que a função usa (PIX), com o comportamento
assíncrono do Mercado Pago: order criada "action_required", aprovada depois (pagador "APRO" no teste ou
/__mock/pay), notificações do tópico order assinadas (x-signature), cancelamento, reembolso e /users/me.
Controle dos testes: POST /__mock/{pay|pay_silent|expire|reset|state|config}."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import random
import string
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 54340
TOKEN = 'APP_USR-teste-123456'
FN = 'http://127.0.0.1:54330/pagamentos'
SECRET = 'segredo-das-notificacoes-de-teste'
SELLER_EMAIL = 'financeiro@trekko.com.br'
# QR de verdade (PNG 1x1) para a tela mostrar uma imagem válida
PNG = base64.b64encode(bytes.fromhex(
    '89504e470d0a1a0a0000000d4948445200000001000000010806000000'
    '1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082')).decode()
S = {}
lock = threading.Lock()


def reset():
    S.clear()
    S.update(orders={}, idem={}, log=[], webhooks_sent=[],
             cfg={'autopay_delay': 1.0, 'webhooks': True, 'async_qr': False, 'fail_create': None,
                  'refund_async': False, 'fail_refund': None, 'fail_cancel': None, 'bad_signature': False,
                  'lowercase_id': True})


reset()


def oid(prefix):
    return prefix + '01' + ''.join(random.choice(string.ascii_uppercase + string.digits) for _ in range(24))


def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def send_webhook(o, action):
    if not S['cfg']['webhooks']:
        return
    data_id = o['id'].lower() if S['cfg']['lowercase_id'] else o['id']
    body = {'action': action, 'api_version': 'v1', 'application_id': '1234567890', 'date_created': now_iso(),
            'id': str(random.randint(10**11, 10**12)), 'live_mode': False, 'type': 'order', 'user_id': '987654321',
            'data': {'id': o['id'], 'status': o['status'], 'status_detail': o['status_detail'],
                     'total_paid_amount': o.get('total_paid_amount'), 'external_reference': o['external_reference'], 'version': 3}}
    ts = str(int(time.time()))
    rid = str(uuid.uuid4())
    manifest = f'id:{data_id};request-id:{rid};ts:{ts};'
    v1 = hmac.new((SECRET + ('x' if S['cfg']['bad_signature'] else '')).encode(), manifest.encode(), hashlib.sha256).hexdigest()
    url = FN + '/webhook?' + urllib.parse.urlencode({'data.id': data_id, 'type': 'order'})
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'x-signature': f'ts={ts},v1={v1}', 'x-request-id': rid})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            S['webhooks_sent'].append((action, o['id'], r.status))
    except urllib.error.HTTPError as e:
        S['webhooks_sent'].append((action, o['id'], e.code))
    except Exception as e:  # noqa
        S['webhooks_sent'].append((action, o['id'], str(e)))


def later(delay, fn, *a):
    def run():
        time.sleep(delay)
        fn(*a)
    threading.Thread(target=run, daemon=True).start()


def set_status(o, status, detail, pay_status=None, pay_detail=None):
    o['status'], o['status_detail'] = status, detail
    p = o['transactions']['payments'][0]
    p['status'], p['status_detail'] = pay_status or status, pay_detail or detail
    o['last_updated_date'] = now_iso()


def do_pay(order_id, notify=True):
    with lock:
        o = S['orders'][order_id]
        if o['status'] != 'action_required':
            return
        set_status(o, 'processed', 'accredited')
        o['total_paid_amount'] = o['total_amount']
        o['transactions']['payments'][0]['paid_amount'] = o['total_amount']
    if notify:
        send_webhook(o, 'order.processed')


def do_expire(order_id):
    with lock:
        o = S['orders'][order_id]
        if o['status'] != 'action_required':
            return
        set_status(o, 'expired', 'expired')
    send_webhook(o, 'order.expired')


def finish_refund(order_id):
    with lock:
        o = S['orders'][order_id]
        set_status(o, 'refunded', 'refunded')
        for r in o['transactions'].get('refunds', []):
            r['status'] = 'processed'
    send_webhook(o, 'order.refunded')


def err(code, message, status=400):
    return status, {'errors': [{'code': code, 'message': message, 'details': []}]}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.handle_req('GET')

    def do_POST(self):
        self.handle_req('POST')

    def do_PUT(self):
        self.handle_req('PUT')

    def handle_req(self, method):
        u = urllib.parse.urlparse(self.path)
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b''
        body = json.loads(raw) if raw else None
        path = u.path
        if path.startswith('/__mock/'):
            return self._send(*self.control(path.split('/')[2], body or {}))
        S['log'].append((method, path, self.headers.get('X-Idempotency-Key')))
        if self.headers.get('Authorization') != f'Bearer {TOKEN}':
            return self._send(401, {'code': 'unauthorized', 'message': 'invalid access token'})
        if method == 'GET' and path == '/users/me':
            return self._send(200, {'id': 987654321, 'nickname': 'TREKKO', 'site_id': 'MLB', 'email': SELLER_EMAIL})
        if method == 'POST' and path == '/v1/orders':
            return self._send(*self.create(body or {}))
        parts = path.strip('/').split('/')
        if len(parts) >= 3 and parts[0] == 'v1' and parts[1] == 'orders':
            o = S['orders'].get(parts[2])
            if not o:
                return self._send(*err('order_not_found', 'Order not found', 404))
            if method == 'GET' and len(parts) == 3:
                return self._send(200, o)
            if method == 'POST' and len(parts) == 4 and parts[3] == 'cancel':
                return self._send(*self.cancel(o))
            if method == 'POST' and len(parts) == 4 and parts[3] == 'refund':
                return self._send(*self.refund(o, body))
        return self._send(404, {'message': 'not found'})

    def create(self, b):
        key = self.headers.get('X-Idempotency-Key')
        if not key:
            return err('empty_required_header', 'X-Idempotency-Key is required')
        if key in S['idem']:
            return 201, S['orders'][S['idem'][key]]
        pays = (b.get('transactions') or {}).get('payments') or []
        if b.get('type') != 'online' or b.get('processing_mode') != 'automatic' or len(pays) != 1:
            return err('invalid_properties', 'type/processing_mode/transactions')
        p = pays[0]
        if p.get('payment_method') != {'id': 'pix', 'type': 'bank_transfer'}:
            return err('invalid_properties', 'payment_method')
        if not isinstance(b.get('total_amount'), str) or b['total_amount'] != p.get('amount'):
            return err('invalid_total_amount', 'total_amount must equal the sum of transactions.payments.amount')
        exp = p.get('expiration_time', 'P1D')
        mins = int(exp[2:-1]) if exp.startswith('PT') and exp.endswith('M') else 1440
        if mins < 30 or mins > 43200:
            return err('property_value', 'expiration_time out of range')
        payer = b.get('payer') or {}
        if not payer.get('email'):
            return err('required_properties', 'payer.email is required')
        if payer['email'] == SELLER_EMAIL:
            return err('property_value', 'payer.email: payer and collector cannot be the same user')
        if len(b.get('external_reference') or '') > 64:
            return err('property_value', 'external_reference too long')
        o = {'id': oid('ORD'), 'type': 'online', 'processing_mode': 'automatic', 'external_reference': b['external_reference'],
             'total_amount': b['total_amount'], 'description': b.get('description'), 'country_code': 'BRA',
             'status': 'action_required', 'status_detail': 'waiting_transfer', 'capture_mode': 'automatic',
             'created_date': now_iso(), 'last_updated_date': now_iso(), 'user_id': '987654321',
             '_payer': payer,
             'transactions': {'payments': [{
                 'id': oid('PAY'), 'reference_id': str(random.randint(10**10, 10**11)), 'amount': p['amount'],
                 'status': 'action_required', 'status_detail': 'waiting_transfer',
                 'date_of_expiration': (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=mins)).isoformat(timespec='milliseconds'),
                 'payment_method': {'id': 'pix', 'type': 'bank_transfer',
                                    'ticket_url': 'https://www.mercadopago.com.br/sandbox/payments/123/ticket?caller_id=1&hash=abc',
                                    'qr_code': '00020126580014br.gov.bcb.pix0136' + str(uuid.uuid4()) + '5204000053039865406' + p['amount'],
                                    'qr_code_base64': PNG}}]}}
        if S['cfg']['fail_create']:
            set_status(o, 'failed', S['cfg']['fail_create'])
            S['orders'][o['id']] = o
            return 402, o
        S['orders'][o['id']] = o
        S['idem'][key] = o['id']
        out = json.loads(json.dumps(o))
        if S['cfg']['async_qr']:
            for k in ('qr_code', 'qr_code_base64', 'ticket_url'):
                out['transactions']['payments'][0]['payment_method'].pop(k, None)
        if payer.get('first_name') == 'APRO' and S['cfg']['autopay_delay'] is not None:
            later(S['cfg']['autopay_delay'], do_pay, o['id'])
        return 201, out

    def cancel(self, o):
        if S['cfg']['fail_cancel']:
            return err(S['cfg']['fail_cancel'], 'cancel failed', 500)
        if o['status'] != 'action_required':
            return err('cannot_cancel_order', f'Order with status {o["status"]} cannot be canceled', 409)
        set_status(o, 'canceled', 'canceled')
        later(0.2, send_webhook, o, 'order.canceled')
        return 200, o

    def refund(self, o, body):
        if body:
            return err('unsupported_properties', 'partial refunds not used by Trekko')
        if S['cfg']['fail_refund']:
            return err(S['cfg']['fail_refund'], 'refund refused')
        if o['status'] == 'refunded' or o['status_detail'] == 'refunded':
            return err('cannot_refund_order', 'Order already refunded')
        if o['status'] != 'processed':
            return err('cannot_refund_order', 'Only processed orders can be refunded')
        o['transactions'].setdefault('refunds', []).append({'id': oid('REF'), 'transaction_id': o['transactions']['payments'][0]['id'],
                                                           'amount': o['total_amount'], 'status': 'in_process'})
        if S['cfg']['refund_async']:
            later(0.8, finish_refund, o['id'])
            return 201, o
        set_status(o, 'refunded', 'refunded')
        o['transactions']['refunds'][-1]['status'] = 'processed'
        later(0.2, send_webhook, o, 'order.refunded')
        return 201, o

    def control(self, cmd, b):
        if cmd == 'reset':
            reset()
            return 200, {'ok': True}
        if cmd == 'config':
            S['cfg'].update(b)
            return 200, S['cfg']
        if cmd == 'state':
            return 200, {k: v for k, v in S.items() if k != 'idem'}
        if cmd == 'pay':
            do_pay(b['id'], notify=True)
            return 200, {'ok': True}
        if cmd == 'pay_silent':
            do_pay(b['id'], notify=False)
            return 200, {'ok': True}
        if cmd == 'expire':
            do_expire(b['id'])
            return 200, {'ok': True}
        return 404, {'error': 'comando desconhecido'}


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
