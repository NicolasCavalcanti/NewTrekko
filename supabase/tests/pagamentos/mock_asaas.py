"""Asaas de mentira (porta 54340) — imita o que a função usa e o comportamento assíncrono do Asaas:
  clientes, cobranças PIX (QR), remoção, estorno, transferências, saldo, webhooks configurados,
  endpoints do sandbox (confirmar pagamento / estorno). Envia webhooks à função e, se a validação de
  saque estiver ligada, consulta /validacao-saque antes de concluir transferências e estornos.
Controle dos testes: POST /__mock/{pay|reset|state|config}."""
import json
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 54340
KEY = 'asaas-test-key'
FN = 'http://127.0.0.1:54330/pagamentos'
WEBHOOK_TOKEN = 'webhook-token-de-teste-com-mais-de-32-caracteres'
FEE = 0.99
S = {}
lock = threading.Lock()


def reset():
    S.clear()
    S.update(customers={}, payments={}, transfers={}, log=[], webhooks_sent=[], validations=[],
             cfg={'validation': True, 'delay': 0.3, 'fail_transfer': False, 'phone_plus55': False,
                  'transfer_status': 'DONE', 'fail_refund': False})


reset()


def send_webhook(event, obj_key, obj):
    body = {'id': 'evt_' + uuid.uuid4().hex[:14], 'event': event, 'dateCreated': time.strftime('%Y-%m-%d %H:%M:%S'), obj_key: obj}
    req = urllib.request.Request(FN + '/webhook', data=json.dumps(body).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'asaas-access-token': WEBHOOK_TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            S['webhooks_sent'].append((event, obj.get('id'), r.status))
    except urllib.error.HTTPError as e:
        S['webhooks_sent'].append((event, obj.get('id'), e.code))
    except Exception as e:  # noqa
        S['webhooks_sent'].append((event, obj.get('id'), str(e)))


def validate(op_type, key, obj):
    if not S['cfg']['validation']:
        return 'APPROVED'
    req = urllib.request.Request(FN + '/validacao-saque', data=json.dumps({'type': op_type, key: obj}).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'asaas-access-token': WEBHOOK_TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())
    except Exception as e:  # noqa
        d = {'status': 'ERROR', 'error': str(e)}
    S['validations'].append((op_type, obj.get('id'), d))
    return d.get('status')


def later(fn, *a):
    def run():
        time.sleep(S['cfg']['delay'])
        fn(*a)
    threading.Thread(target=run, daemon=True).start()


def masked(doc):
    return f'***.{doc[3:6]}.{doc[6:9]}-**' if len(doc) == 11 else f'**.{doc[2:5]}.{doc[5:8]}/****-**'


# chaves PIX "do DICT" de teste: chave → CPF do dono
DICT = {'gabriel@example.com': '11144477735', '47996515839': '52998224725', '+5547996515839': '52998224725'}


def payment_received(pid):
    p = S['payments'][pid]
    p.update(status='RECEIVED', netValue=round(p['value'] - FEE, 2), clientPaymentDate=time.strftime('%Y-%m-%d'))
    send_webhook('PAYMENT_RECEIVED', 'payment', dict(p))


def finish_refund(pid, ok=True):
    p = S['payments'][pid]
    if ok:
        p['status'] = 'REFUNDED'
        send_webhook('PAYMENT_REFUNDED', 'payment', dict(p))
    else:
        p['status'] = 'RECEIVED'
        send_webhook('PAYMENT_REFUND_DENIED', 'payment', dict(p))


def process_refund(pid, value):
    p = S['payments'][pid]
    refund = {'id': 'rf_' + uuid.uuid4().hex[:10], 'value': value, 'payment': pid, 'status': 'AWAITING_CRITICAL_ACTION_AUTHORIZATION'}
    decision = validate('PIX_REFUND', 'pixRefund', refund)
    if decision != 'APPROVED':
        p['status'] = 'RECEIVED'
        send_webhook('PAYMENT_REFUND_DENIED', 'payment', dict(p))
        return
    send_webhook('PAYMENT_REFUND_IN_PROGRESS', 'payment', dict(p))
    finish_refund(pid, not S['cfg']['fail_refund'])


def process_transfer(tid):
    t = S['transfers'][tid]
    decision = validate('TRANSFER', 'transfer', dict(t))
    if decision != 'APPROVED':
        t.update(status='CANCELLED', failReason='Saque recusado pela validação do cliente')
        send_webhook('TRANSFER_CANCELLED', 'transfer', dict(t))
        return
    if S['cfg']['transfer_status'] == 'FAILED':
        t.update(status='FAILED', failReason='Chave Pix não encontrada')
        send_webhook('TRANSFER_FAILED', 'transfer', dict(t))
        return
    t['status'] = 'DONE'
    send_webhook('TRANSFER_DONE', 'transfer', dict(t))


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def _send(self, status, obj):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def err(self, status, desc):
        return self._send(status, {'errors': [{'code': 'invalid', 'description': desc}]})

    def do_GET(self):
        self.route('GET')

    def do_POST(self):
        self.route('POST')

    def do_PUT(self):
        self.route('PUT')

    def do_DELETE(self):
        self.route('DELETE')

    def route(self, method):
        u = urllib.parse.urlparse(self.path)
        path, q = u.path, urllib.parse.parse_qs(u.query)
        n = int(self.headers.get('Content-Length') or 0)
        body = json.loads(self.rfile.read(n) or b'{}') if n else {}
        if path.startswith('/__mock/'):
            return self.control(path.split('/')[2], body)
        if self.headers.get('access_token') != KEY:
            return self._send(401, {'errors': [{'code': 'invalid_access_token', 'description': 'A chave de API fornecida é inválida'}]})
        if not self.headers.get('User-Agent'):
            return self.err(400, 'User-Agent obrigatório')
        S['log'].append((method, path))
        with lock:
            return self.api(method, path, q, body)

    def control(self, cmd, body):
        if cmd == 'reset':
            reset()
            return self._send(200, {'ok': True})
        if cmd == 'config':
            S['cfg'].update(body)
            return self._send(200, S['cfg'])
        if cmd == 'pay':
            later(payment_received, body['id'])
            return self._send(200, {'ok': True})
        if cmd == 'receive_silent':  # pago no Asaas, mas o webhook não chega
            p = S['payments'][body['id']]
            p.update(status='RECEIVED', netValue=round(p['value'] - FEE, 2))
            return self._send(200, {'ok': True})
        if cmd == 'state':
            return self._send(200, {k: v for k, v in S.items()})
        return self._send(404, {})

    def api(self, method, path, q, body):
        parts = path.strip('/').split('/')  # v3, recurso, id, ação
        res = parts[1] if len(parts) > 1 else ''
        if res == 'customers':
            if method == 'GET' and len(parts) == 2:
                ext = (q.get('externalReference') or [None])[0]
                data = [c for c in S['customers'].values() if c.get('externalReference') == ext]
                return self._send(200, {'object': 'list', 'data': data, 'totalCount': len(data)})
            if method == 'POST' and len(parts) == 2 or method in ('PUT', 'POST') and len(parts) == 3:
                cpf = str(body.get('cpfCnpj', ''))
                if len(cpf) != 11 or cpf == '00000000000':
                    return self.err(400, 'O CPF/CNPJ informado é inválido.')
                cid = parts[2] if len(parts) == 3 else 'cus_' + uuid.uuid4().hex[:12]
                c = S['customers'].setdefault(cid, {'object': 'customer', 'id': cid})
                c.update(body)
                return self._send(200, c)
        if res == 'payments':
            if method == 'POST' and len(parts) == 2:
                if body.get('customer') not in S['customers']:
                    return self.err(400, 'Cliente inválido.')
                if body.get('billingType') != 'PIX' or float(body.get('value', 0)) < 5:
                    return self.err(400, 'Valor ou forma de pagamento inválidos.')
                pid = 'pay_' + uuid.uuid4().hex[:16]
                p = {'object': 'payment', 'id': pid, 'status': 'PENDING', 'deleted': False,
                     'invoiceUrl': f'https://sandbox.asaas.com/i/{pid[4:]}', **body}
                S['payments'][pid] = p
                later(send_webhook, 'PAYMENT_CREATED', 'payment', dict(p))
                return self._send(200, p)
            pid = parts[2] if len(parts) > 2 else None
            p = S['payments'].get(pid)
            if not p:
                return self.err(404, 'Cobrança não encontrada.')
            if method == 'GET' and len(parts) == 3:
                return self._send(200, p)
            if method == 'GET' and parts[3] == 'pixQrCode':
                return self._send(200, {'encodedImage': 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
                                        'payload': f'00020126580014br.gov.bcb.pix0136{pid}520400005303986540{p["value"]:.2f}5802BR',
                                        'expirationDate': '2099-12-31 23:59:59'})
            if method == 'DELETE':
                if p['status'] != 'PENDING':
                    return self.err(400, 'Não é possível remover uma cobrança recebida.')
                p['deleted'] = True
                later(send_webhook, 'PAYMENT_DELETED', 'payment', dict(p))
                return self._send(200, {'deleted': True, 'id': pid})
            if method == 'POST' and parts[3] == 'refund':
                if p['status'] not in ('RECEIVED', 'CONFIRMED'):
                    return self.err(400, 'Cobrança não pode ser estornada.')
                p['status'] = 'REFUND_IN_PROGRESS'
                later(process_refund, pid, body.get('value', p['value']))
                return self._send(200, p)
        if res == 'transfers' and method == 'POST':
            if S['cfg']['fail_transfer']:
                return self.err(400, 'Saldo insuficiente.')
            key = str(body.get('pixAddressKey', ''))
            if body.get('pixAddressKeyType') == 'PHONE' and S['cfg']['phone_plus55'] and not key.startswith('+55'):
                return self.err(400, 'Chave Pix inválida.')
            owner = DICT.get(key, '00000000000')
            tid = 'tra_' + uuid.uuid4().hex[:12]
            t = {'object': 'transfer', 'id': tid, 'type': 'PIX', 'value': body['value'], 'netValue': body['value'], 'transferFee': 0,
                 'status': 'PENDING', 'authorized': True, 'externalReference': body.get('externalReference'),
                 'operationType': 'PIX', 'description': body.get('description'),
                 'bankAccount': {'cpfCnpj': masked(owner), 'pixAddressKey': key, 'ownerName': 'TITULAR'}}
            S['transfers'][tid] = t
            later(process_transfer, tid)
            return self._send(200, t)
        if res == 'finance' and method == 'GET':
            return self._send(200, {'balance': 1000})
        if res == 'webhooks' and method == 'GET':
            return self._send(200, {'data': [{'id': 'wh1', 'url': FN + '/webhook', 'enabled': True, 'interrupted': False}]})
        if res == 'sandbox' and parts[2] == 'payment':
            pid = parts[3]
            if parts[4] == 'confirm':
                payment_received(pid)
                return self._send(200, S['payments'][pid])
            if parts[4] == 'refund':
                later(finish_refund, pid, parts[5] == 'confirm')
                return self._send(200, S['payments'][pid])
        return self.err(404, f'rota {method} {path} não existe no mock')


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    print(f'mock asaas em {PORT}', flush=True)
    srv.serve_forever()
