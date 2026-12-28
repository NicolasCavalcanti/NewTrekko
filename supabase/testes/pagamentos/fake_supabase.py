"""Supabase de mentira para testes locais (porta 54321):
  /auth/v1/user                 — valida o JWT de teste (sem assinatura) e devolve o usuário de auth.users
  /auth/v1/token, /auth/v1/logout — sessão de teste para o navegador
  /rest/v1/rpc/<fn>             — chama public.<fn> no Postgres local com o papel e as claims do token (como o PostgREST)
  /rest/v1/<tabela>             — subconjunto do PostgREST (select com eq/neq/in/ilike/order/limit, insert, update, delete)
  /functions/v1/pagamentos/...  — repassa para a função Deno (porta 54330)
"""
import base64
import json
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg

DSN = 'host=/tmp/pgt port=54329 user=postgres dbname=trekko'
SERVICE_KEY = 'service-role-test-key'
ANON_KEY = 'anon-test-key'
FN_URL = 'http://127.0.0.1:54330'
FORM_URL = 'http://127.0.0.1:54331'
SENHA = 'teste123'  # vale para qualquer conta do banco local
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 54321
_sig_cache = {}
_lock = threading.Lock()


def b64d(s):
    s += '=' * (-len(s) % 4)
    return json.loads(base64.urlsafe_b64decode(s))


def claims_from(headers):
    auth = headers.get('Authorization') or headers.get('authorization') or ''
    tok = auth.replace('Bearer ', '').strip() or headers.get('apikey', '')
    if tok == SERVICE_KEY:
        return {'role': 'service_role'}
    if tok in ('', ANON_KEY):
        return {'role': 'anon'}
    try:
        p = b64d(tok.split('.')[1])
        return {'role': p.get('role', 'authenticated'), 'sub': p.get('sub'), 'email': p.get('email')}
    except Exception:  # noqa
        return None


def fn_sig(conn, name):
    with _lock:
        if name in _sig_cache:
            return _sig_cache[name]
    row = conn.execute("""select p.proargnames, array(select format_type(t, null) from unnest(p.proargtypes) t)
                            from pg_proc p join pg_namespace n on n.oid = p.pronamespace
                           where n.nspname = 'public' and p.proname = %s""", (name,)).fetchone()
    sig = dict(zip(row[0] or [], row[1] or [])) if row else None
    with _lock:
        _sig_cache[name] = sig
    return sig


def with_role(conn, claims):
    if claims['role'] != 'sql':
        conn.execute(f"set local role {claims['role']}")
        conn.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))


def adapt(v, typ):
    if v is None:
        return None
    if typ in ('jsonb', 'json'):
        return json.dumps(v)
    if isinstance(v, (dict, list)):
        return json.dumps(v)
    return v


OPS = {'eq': '=', 'neq': '<>', 'gt': '>', 'gte': '>=', 'lt': '<', 'lte': '<=', 'ilike': 'ilike', 'like': 'like', 'is': 'is'}


def where_clause(params):
    conds, vals = [], []
    for k, vs in params.items():
        if k in ('select', 'order', 'limit', 'offset', 'on_conflict', 'columns'):
            continue
        for v in vs:
            m = re.match(r'^(not\.)?(eq|neq|gt|gte|lt|lte|ilike|like|is|in)\.(.*)$', v)
            if not m:
                continue
            neg, op, val = m.groups()
            col = '"' + k.replace('"', '') + '"'
            if op == 'in':
                items = [x.strip().strip('"') for x in val.strip('()').split(',') if x.strip()]
                conds.append(f"{'not ' if neg else ''}{col}::text = any(%s)")
                vals.append(items)
            elif op == 'is':
                conds.append(f"{col} is {'not ' if neg else ''}{'null' if val == 'null' else val}")
            else:
                if op in ('ilike', 'like'):
                    val = val.replace('*', '%')
                conds.append(f"{'not ' if neg else ''}{col}::text {OPS[op]} %s")
                vals.append(val)
    return (' where ' + ' and '.join(conds)) if conds else '', vals


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def _send(self, status, body=b'', ctype='application/json', extra=None):
        if isinstance(body, (dict, list)) or body is None or isinstance(body, (int, float, bool)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', self.headers.get('Origin', '*'))
        self.send_header('Access-Control-Allow-Headers', 'authorization,apikey,content-type,x-client-info,prefer,accept-profile,content-profile,range')
        self.send_header('Access-Control-Allow-Methods', 'GET,POST,PUT,PATCH,DELETE,OPTIONS')
        self.send_header('Access-Control-Expose-Headers', 'content-range')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return self.rfile.read(n) if n else b''

    def do_OPTIONS(self):
        self._send(200, b'', 'text/plain')

    def do_GET(self):
        self.route('GET')

    def do_POST(self):
        self.route('POST')

    def do_PATCH(self):
        self.route('PATCH')

    def do_PUT(self):
        self.route('PUT')

    def do_DELETE(self):
        self.route('DELETE')

    def route(self, method):
        u = urllib.parse.urlparse(self.path)
        path, params = u.path, urllib.parse.parse_qs(u.query, keep_blank_values=True)
        raw = self._body() if method in ('POST', 'PATCH', 'PUT', 'DELETE') else b''
        try:
            if path.startswith('/functions/v1/'):
                return self.proxy(method, path.replace('/functions/v1', ''), u.query, raw)
            if path == '/auth/v1/user':
                return self.auth_user(raw if method == 'PUT' else None)
            if path == '/auth/v1/token':
                return self.auth_token(json.loads(raw or b'{}'))
            if path == '/auth/v1/logout':
                return self._send(204, b'')
            if path.startswith('/rest/v1/rpc/'):
                return self.rpc(path.rsplit('/', 1)[1], raw)
            if path.startswith('/rest/v1/'):
                return self.table(method, path.split('/')[3], params, raw)
            return self._send(404, {'message': 'not found'})
        except psycopg.Error as e:
            msg = (e.diag.message_primary if getattr(e, 'diag', None) else None) or str(e)
            return self._send(400, {'code': getattr(e, 'sqlstate', None), 'message': msg, 'details': None, 'hint': None})

    def proxy(self, method, path, query, raw):
        req = urllib.request.Request((FORM_URL if path.startswith('/formularios') else FN_URL) + path + (('?' + query) if query else ''), data=raw or None, method=method)
        for k in ('Authorization', 'Content-Type', 'apikey', 'asaas-access-token'):
            if self.headers.get(k):
                req.add_header(k, self.headers.get(k))
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return self._send(r.status, r.read(), r.headers.get('Content-Type', 'application/json'))
        except urllib.error.HTTPError as e:
            return self._send(e.code, e.read(), e.headers.get('Content-Type', 'application/json'))

    def auth_token(self, b):
        with psycopg.connect(DSN) as conn:
            row = conn.execute('select id::text, email, raw_user_meta_data from auth.users where lower(email) = lower(%s)', (b.get('email') or '',)).fetchone()
        if not row or b.get('password') != SENHA:
            return self._send(400, {'code': 400, 'error_code': 'invalid_credentials', 'msg': 'Invalid login credentials'})
        exp = int(time.time()) + 3600
        parte = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
        tok = f"{parte({'alg': 'HS256', 'typ': 'JWT'})}.{parte({'sub': row[0], 'email': row[1], 'role': 'authenticated', 'exp': exp})}.{parte({'x': 1})}"
        return self._send(200, {'access_token': tok, 'token_type': 'bearer', 'expires_in': 3600, 'expires_at': exp, 'refresh_token': 'teste',
                                'user': {'id': row[0], 'aud': 'authenticated', 'role': 'authenticated', 'email': row[1], 'user_metadata': row[2] or {}, 'app_metadata': {}}})

    def auth_user(self, novo=None):
        c = claims_from(self.headers)
        if not c or not c.get('sub'):
            return self._send(401, {'code': 401, 'msg': 'invalid JWT'})
        with psycopg.connect(DSN) as conn:
            if novo:
                conn.execute('update auth.users set raw_user_meta_data = raw_user_meta_data || %s::jsonb where id = %s', (json.dumps(json.loads(novo).get('data') or {}), c['sub']))
            row = conn.execute('select id::text, email, raw_user_meta_data from auth.users where id = %s', (c['sub'],)).fetchone()
        if not row:
            return self._send(401, {'code': 401, 'msg': 'user not found'})
        return self._send(200, {'id': row[0], 'aud': 'authenticated', 'role': 'authenticated', 'email': row[1],
                                'user_metadata': row[2] or {}, 'app_metadata': {'provider': 'email'}})

    def rpc(self, name, raw):
        c = claims_from(self.headers)
        if c is None:
            return self._send(401, {'message': 'JWT inválido'})
        args = json.loads(raw or b'{}') if raw else {}
        with psycopg.connect(DSN) as conn:
            sig = fn_sig(conn, name)
            if sig is None:
                return self._send(404, {'code': 'PGRST202', 'message': f'Could not find the function public.{name}'})
            parts, vals = [], []
            for k, v in args.items():
                typ = sig.get(k)
                if typ is None:
                    return self._send(404, {'code': 'PGRST202', 'message': f'unknown arg {k}'})
                parts.append(f'{k} => %s::{typ}')
                vals.append(adapt(v, typ))
            with conn.transaction():
                with_role(conn, c)
                row = conn.execute(f"select to_jsonb(public.{name}({', '.join(parts)}))", vals).fetchone()
        return self._send(200, json.dumps(row[0], ensure_ascii=False).encode())  # texto também sai como JSON, igual ao PostgREST

    def table(self, method, table, params, raw):
        if not re.match(r'^[a-z_]+$', table):
            return self._send(400, {'message': 'bad table'})
        c = claims_from(self.headers) or {'role': 'anon'}
        single = 'vnd.pgrst.object' in (self.headers.get('Accept') or '')
        where, vals = where_clause(params)
        with psycopg.connect(DSN) as conn:
            with conn.transaction():
                with_role(conn, c)
                if method == 'GET':
                    order = ''
                    if params.get('order'):
                        col, *d = params['order'][0].split('.')
                        order = f' order by "{col}" {"desc" if "desc" in d else "asc"}'
                    limit = f" limit {int(params['limit'][0])}" if params.get('limit') else ''
                    rows = conn.execute(f'select coalesce(jsonb_agg(t), \'[]\') from (select * from public.{table}{where}{order}{limit}) t', vals).fetchone()[0]
                elif method == 'POST':
                    data = json.loads(raw or b'{}')
                    items = data if isinstance(data, list) else [data]
                    rows = []
                    for it in items:
                        cols = list(it.keys())
                        ph = ', '.join(['%s'] * len(cols))
                        vv = [json.dumps(v) if isinstance(v, (dict, list)) else v for v in it.values()]
                        conflict = ''
                        if params.get('on_conflict'):
                            oc = params['on_conflict'][0]
                            upd = ', '.join(f'"{k}" = excluded."{k}"' for k in cols if k != oc)
                            conflict = f' on conflict ("{oc}") do update set {upd}'
                        r = conn.execute(f'insert into public.{table} ({", ".join(chr(34)+k+chr(34) for k in cols)}) values ({ph}){conflict} returning to_jsonb(public.{table}.*)', vv).fetchone()
                        rows.append(r[0])
                elif method == 'PATCH':
                    data = json.loads(raw or b'{}')
                    sets = ', '.join(f'"{k}" = %s' for k in data)
                    vv = [json.dumps(v) if isinstance(v, (dict, list)) else v for v in data.values()]
                    rows = [r[0] for r in conn.execute(f'update public.{table} set {sets}{where} returning to_jsonb(public.{table}.*)', vv + vals).fetchall()]
                elif method == 'DELETE':
                    rows = [r[0] for r in conn.execute(f'delete from public.{table}{where} returning to_jsonb(public.{table}.*)', vals).fetchall()]
                else:
                    return self._send(405, {'message': 'method'})
        if single:
            if len(rows) != 1:
                return self._send(406, {'code': 'PGRST116', 'message': 'JSON object requested, multiple (or no) rows returned'})
            return self._send(200, rows[0])
        return self._send(200 if method != 'POST' else 201, rows)


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    print(f'fake supabase em {PORT}', flush=True)
    srv.serve_forever()
