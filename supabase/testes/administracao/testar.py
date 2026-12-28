"""Regras da administração (008) e dos formulários (006) no Postgres local, imitando o PostgREST.
Uso: supabase/testes/subir-banco.sh && python3 supabase/testes/administracao/testar.py   (precisa de psycopg)"""
import json, sys
import psycopg

con = psycopg.connect('host=/tmp/pgt port=54329 user=postgres dbname=trekko', autocommit=True)
CHEFE, ATEND, FIN, COMUM = (f'99999999-0000-0000-0000-00000000000{i}' for i in range(1, 5))
falhas = 0

def ok(nome, cond, detalhe=''):
    global falhas
    falhas += not cond
    print(('ok    ' if cond else 'FALHA ') + nome + ('' if cond else f': {detalhe}'))

def sql(q, *a):
    c = con.execute(q, a)
    return c.fetchone()[0] if c.description else None

def rpc(papel, uid, fn, **kw):
    with con.transaction():
        con.execute(f'set local role {papel}')
        con.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps({'role': papel, **({'sub': uid} if uid else {})}),))
        args = ', '.join(f'{k} => %s' for k in kw)
        return con.execute(f'select public.{fn}({args})', [json.dumps(v) if isinstance(v, dict) else v for v in kw.values()]).fetchone()[0]

def erro(papel, uid, fn, trecho, **kw):
    try:
        r = rpc(papel, uid, fn, **kw)
        return False, f'passou: {r}'
    except psycopg.Error as e:
        return trecho in str(e), str(e)[:120]

for i, (u, e) in enumerate(((CHEFE, 'chefe'), (ATEND, 'atend'), (FIN, 'fin'), (COMUM, 'comum'))):
    sql('insert into auth.users (id, email) values (%s, %s) on conflict do nothing', u, f'{e}@teste.trekko')
sql("select adm.definir_papel('chefe@teste.trekko', 'admin')")
rpc('authenticated', CHEFE, 'adm_equipe_definir', p_email='ATEND@teste.trekko', p_papel='atendimento')
rpc('authenticated', CHEFE, 'adm_equipe_definir', p_email='fin@teste.trekko', p_papel='financeiro')

# ── Quem pode o quê ──
PERM = 'permission denied'
NEGA = 'não tem permissão'
for fn, kw in (('adm_painel', {}), ('adm_mensagens', {}), ('adm_perfis', {}), ('adm_financeiro', {}), ('adm_equipe', {})):
    ok(f'{fn}: visitante não executa', *erro('anon', None, fn, PERM, **kw))
    ok(f'{fn}: conta comum é recusada', *erro('authenticated', COMUM, fn, NEGA, **kw))
    ok(f'{fn}: administrador entra', rpc('authenticated', CHEFE, fn, **kw) is not None)
ok('atendimento não vê o financeiro', *erro('authenticated', ATEND, 'adm_financeiro', NEGA))
ok('financeiro não lê mensagens', *erro('authenticated', FIN, 'adm_mensagens', NEGA))
ok('financeiro não mexe na equipe', *erro('authenticated', FIN, 'adm_equipe_definir', NEGA, p_email='comum@teste.trekko', p_papel='admin'))
ok('última conta de administrador não sai', *erro('authenticated', CHEFE, 'adm_equipe_definir', 'única conta', p_email='chefe@teste.trekko', p_papel=''))
for papel in ('anon', 'authenticated'):
    for alvo in ('adm.equipe', 'adm.perfis_guia', 'forms.mensagens', 'billing.painel_chaves_pix'):
        try:
            with con.transaction():
                con.execute(f'set local role {papel}'); con.execute(f'select * from {alvo}')
            ok(f'{papel} não lê {alvo} direto', False, 'leu')
        except psycopg.Error as e:
            ok(f'{papel} não lê {alvo} direto', PERM in str(e), str(e))
    ok(f'{papel} não envia formulário pelo banco', *erro(papel, COMUM if papel != 'anon' else None, 'svc_form_health', PERM))

# ── Formulários ──
def enviar(email='ana@exemplo.com', ip='1.1.1.1', tipo='contato', campos=None):
    return rpc('service_role', None, 'svc_form_submit', p_tipo=tipo, p_nome='Ana Teste', p_email=email, p_assunto='Assunto', p_campos=campos or {'mensagem': 'oi'}, p_pagina='/contato/', p_ip=ip, p_agente='teste')
a, b = enviar(), enviar()
ok('mensagem gravada', a['ok'])
ok('clique duplo não duplica', b.get('duplicate') and a['id'] == b['id'], b)
ok('IP não é guardado em claro', sql("select count(*) from forms.mensagens where ip_hash like '%%1.1.1.1%%'") == 0)
for i in range(4): enviar(campos={'mensagem': f'n{i}'})
ok('sexto envio na hora é barrado', enviar(campos={'mensagem': 'n9'}).get('code') == 'limite')
ok('e-mail inválido é recusado', enviar(email='semarroba', ip='2.2.2.2')['code'] == 'email')
f1, f2 = (rpc('service_role', None, 'svc_form_notices_claim', p_limit=3)['items'] for _ in range(2))
ok('fila de avisos não repete', len(f1) == 3 and not {x['id'] for x in f1} & {x['id'] for x in f2}, (f1, f2))
chave = lambda x: sql('select aviso_chave from forms.mensagens where id = %s', x['id'])
rpc('service_role', None, 'svc_form_notice_result', p_id=f1[0]['id'], p_ok=False, p_email_id=None, p_error='rede', p_certo=False)
ok('falha de rede mantém a chave', chave(f1[0]) == f1[0]['aviso_chave'])
rpc('service_role', None, 'svc_form_notice_result', p_id=f1[1]['id'], p_ok=False, p_email_id=None, p_error='422', p_certo=True)
ok('recusa definitiva pede chave nova', chave(f1[1]) is None)
rpc('authenticated', ATEND, 'adm_mensagem_marcar', p_id=a['id'], p_status='respondida')
ok('atendimento responde e a ação fica registrada', sql("select count(*) from adm.registro where acao = 'mensagem' and user_id = %s", ATEND) == 1)

# ── Expedição alterada pelo guia (009) ──
exp = sql("insert into public.expeditions (guide_id, trail_id, title, start_date, capacity, available_spots) values (%s, 1, 'Antes', now() + interval '30 days', 5, 5) returning id", COMUM)
def alterar(uid):
    with con.transaction():
        con.execute('set local role authenticated')
        con.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps({'role': 'authenticated', 'sub': uid}),))
        return con.execute("update public.expeditions set title = 'Depois' where id = %s", (exp,)).rowcount
ok('outra conta não altera a expedição', alterar(FIN) == 0)
ok('o guia altera a própria expedição', alterar(COMUM) == 1 and sql('select title from public.expeditions where id = %s', exp) == 'Depois')

# ── Perfil do guia ──
ped = enviar('guia@exemplo.com', '3.3.3.3', 'ativar_perfil', {'cadastur_numero': '012.345.678-90', 'estado': 'MG', 'cidade': 'Alto Caparaó', 'descricao': 'Bio', 'trilhas': 'Bandeira', 'whatsapp': '33999990000', 'especialidades': ['Trekking'], 'site': 'javascript:alert(1)'})['id']
pid = rpc('authenticated', ATEND, 'adm_perfil_do_pedido', p_mensagem=ped)['id']
pub = lambda n='01234567890': rpc('anon', None, 'perfil_publico', p_numero=n)
ok('perfil aberto não fica público', pub() is None)
ok('site com endereço perigoso é descartado', sql('select site from adm.perfis_guia where id = %s', pid) is None)
ok('número repetido, sem o zero, é recusado', *erro('authenticated', ATEND, 'adm_perfil_do_pedido', 'Já existe', p_mensagem=ped))
ok('não aparece sem titularidade e moderação', *erro('authenticated', ATEND, 'adm_perfil_salvar', 'precisa de titularidade', p_id=pid, p_dados={'visivel': True}))
rpc('authenticated', ATEND, 'adm_perfil_salvar', p_id=pid, p_dados={'titularidade': 'confirmada', 'moderacao': 'aprovada', 'visivel': True})
ok('aprovado aparece, sem o contato', pub()['cidade'] == 'Alto Caparaó' and pub()['whatsapp'] is None, pub())
ok('consulta aceita o número sem o zero', pub('1234567890') is not None)
rpc('authenticated', ATEND, 'adm_perfil_salvar', p_id=pid, p_dados={'mostrar_contato': True})
ok('contato aparece quando autorizado', pub()['whatsapp'] == '33999990000')
ok('nota interna e e-mail nunca saem', not {'nota', 'email', 'titularidade', 'numero'} & set(pub()))
ok('retirar a titularidade de perfil visível exige ocultar', *erro('authenticated', ATEND, 'adm_perfil_salvar', 'precisa de titularidade', p_id=pid, p_dados={'titularidade': 'recusada'}))
rpc('authenticated', ATEND, 'adm_perfil_excluir', p_id=pid)
ok('excluído some', pub() is None)

# ── Financeiro ──
g = sql("insert into auth.users (id, email) values ('99999999-0000-0000-0000-000000000009', 'pix@teste.trekko') on conflict do nothing; ") or '99999999-0000-0000-0000-000000000009'
sql("""insert into public.guide_pix_keys (user_id, pix_key_type, pix_key_value, pix_key_status, document_type, document_number, holder_name, accepted_terms_at)
       values (%s, 'cpf', '52998224725', 'pending', 'cpf', '52998224725', 'Guia Pix', now()) on conflict (user_id) do nothing""", g)
ok('chave pendente aparece na fila', rpc('authenticated', FIN, 'adm_painel')['chaves_pendentes'] >= 1)
ok('recusa sem motivo não passa', *erro('authenticated', FIN, 'adm_chave_decidir', 'motivo', p_user=g, p_aprovar=False, p_nota=''))
rpc('authenticated', FIN, 'adm_chave_decidir', p_user=g, p_aprovar=True, p_nota='documento confere')
ok('aprovação chega à cobrança', sql('select pix_key_status::text from public.guide_pix_keys where user_id = %s', g) == 'active')
ok('contestação inexistente devolve erro claro', *erro('authenticated', FIN, 'adm_contestacao_resolver', 'não encontrada', p_id=999999, p_decisao='liberar', p_nota='teste de erro'))
ok('atendimento não aprova chave', *erro('authenticated', ATEND, 'adm_chave_decidir', NEGA, p_user=g, p_aprovar=True))
print(f'\n{falhas} falha(s)')
sys.exit(bool(falhas))
