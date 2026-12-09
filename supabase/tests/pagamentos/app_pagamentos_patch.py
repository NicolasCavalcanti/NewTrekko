"""App -c1209b (09/12/2026): pagamento por PIX (Mercado Pago, API Orders) ligado ao app.
Parte do conjunto anterior aos pagamentos (-c1208r) e troca a versão em uso nas páginas (-c1209a, que citava o Asaas).
- trekko-pay-c1209b.js (modal do PIX, cancelamento, contestação, ponte /api/trpc/) carregado antes do app;
- useAuth expõe o cliente do Supabase (window.__trekkoSb); index responde /api/trpc/ pela ponte;
- Expedição: "Pagar e Reservar" abre o PIX (antes confirmava a vaga sem pagamento); cancelar reserva paga mostra o reembolso;
  política de cancelamento nova; aviso de PIX pendente;
- Minhas Reservas: estados novos, Pagar com PIX, Contestar, texto do reembolso conforme a data;
- Perfil do guia: dados PIX (em análise/aprovados/recusados, editar), chave aleatória e CNPJ alfanumérico corrigidos,
  repasses com motivo, datas das expedições sem voltar um dia, "Remover" cancela com reembolso quando há pagamento;
- supabaseExpeditions: verificação de inscrição só da própria pessoa; edição sem o "apaga e recria".
Copia o conjunto em uso para um sufixo novo (cache de 4 h do Cloudflare)."""
import glob
import os
import re
import shutil

ROOT = '/home/claude/newtrekko'
A = os.path.join(ROOT, 'assets')
NEW = '-c1209b'
PAY = f'trekko-pay{NEW}.js'
OLD = '-c1208r'  # conjunto anterior aos pagamentos: as correções abaixo partem dele
CUR = re.search(r'index-DSKK19TW(-c12\d\d[a-z0-9]+)\.js', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()).group(1)
assert CUR != NEW and OLD != NEW, (CUR, OLD)
rd = lambda p: open(p, encoding='utf-8').read()


def wr(p, t):
    open(p, 'w', encoding='utf-8').write(t)


files = sorted(glob.glob(os.path.join(A, f'*{OLD}.js')))
assert len(files) == 52, len(files)
assert not glob.glob(os.path.join(A, f'*{NEW}.js')), 'conjunto novo já existe'
for f in files:
    wr(f.replace(f'{OLD}.js', f'{NEW}.js'), rd(f).replace(f'{OLD}.js', f'{NEW}.js'))
shutil.copy('/home/claude/work/pag/front/trekko-pay.js', os.path.join(A, PAY))


def patch(name, pairs):
    p = glob.glob(os.path.join(A, f'{name}-*{NEW}.js'))
    assert len(p) == 1, (name, p)
    t = rd(p[0])
    for old, new in pairs:
        n = t.count(old)
        assert n == 1, (name, n, old[:90])
        t = t.replace(old, new)
    wr(p[0], t)


# ── cliente do Supabase e ponte /api/trpc/
patch('useAuth', [('K=Yn(Qn,Zn);function Te(t)', 'K=Yn(Qn,Zn);typeof window<"u"&&(window.__trekkoSb=K);function Te(t)')])
patch('index', [('fetch(e,t){return Promise.resolve(Nd(e))}',
                 'fetch(e,t){return window.__trekkoApi?window.__trekkoApi.fetch(e,t,Nd,Te):Promise.resolve(Nd(e))}')])

# ── página da expedição
ed = rd(glob.glob(os.path.join(A, f'ExpeditionDetail-*{NEW}.js'))[0])
i0 = ed.index('if(l?.price&&parseFloat(l.price)>0){V(!0),Q(!0);const{checkoutUrl:E,error:$e}=await ls(')
i1 = ed.index('V(!0);const{success:m,error:k}=await te(', i0)
old_paid = ed[i0:i1]
assert old_paid.endswith('y(!1),$(!0);return}'), old_paid[-60:]
patch('ExpeditionDetail', [
    (old_paid,
     'if(l?.price&&parseFloat(l.price)>0){const __p=window.__trekkoPay;if(!__p){h.error("Pagamento indisponível no momento. Recarregue a página.");return}'
     'y(!1);const __r=await __p.checkout({expedition:l,quantity:n,user:r});'
     'if(__r&&(__r.status==="paid"||__r.status==="pending")){__p.remember(c,__r.status==="paid"?"confirmed":"pending_payment"),U(!0),_e(c).then(M)}return}'),
    ('async function De(){if(!r?.openId)return;ue(!0);',
     'async function De(){if(!r?.openId)return;if(l?.price&&parseFloat(l.price)>0){const __r=window.__trekkoPay?await window.__trekkoPay.cancelByExpedition(c):{fallback:!0};'
     'if(!__r.fallback){D(!1);__r.cancelled&&(window.__trekkoPay.remember(c,null),U(!1),_e(c).then(M));return}}ue(!0);'),
    ('e.jsx("li",{children:"Até 7 dias antes: reembolso integral"}),e.jsx("li",{children:"3-7 dias antes: reembolso de 50%"}),e.jsx("li",{children:"Menos de 3 dias: sem reembolso"})',
     'e.jsx("li",{children:"Até 7 dias antes da data: reembolso integral por PIX"}),e.jsx("li",{children:"Menos de 7 dias antes: sem reembolso"}),'
     'e.jsx("li",{children:"Se o guia cancelar ou a expedição não acontecer: reembolso integral"})'),
    ('e.jsx("p",{className:"font-medium text-green-700",children:"Você está inscrito!"})',
     'e.jsx("p",{className:"font-medium text-green-700",children:window.__trekkoPay?.isPending(c)?"PIX aguardando pagamento":"Você está inscrito!"})'),
    ('e.jsx(i,{variant:"outline",className:"w-full text-destructive border-destructive hover:bg-destructive hover:text-destructive-foreground",onClick:()=>D(!0),children:"Cancelar inscrição"})',
     'window.__trekkoPay?.isPending(c)&&e.jsx(i,{className:"w-full",onClick:async()=>{const __r=await window.__trekkoPay.resumeByExpedition(c);'
     '__r&&__r.status==="paid"&&window.location.reload()},children:"Pagar com PIX"}),'
     'e.jsx(i,{variant:"outline",className:"w-full text-destructive border-destructive hover:bg-destructive hover:text-destructive-foreground",onClick:()=>D(!0),children:"Cancelar inscrição"})'),
    ('e.jsx(F,{className:"w-3 h-3 mr-1"}),"Você está inscrito"]})',
     'e.jsx(F,{className:"w-3 h-3 mr-1"}),window.__trekkoPay?.isPending(c)?"Aguardando PIX":"Você está inscrito"]})'),
])

# ── dados de expedição (cliente do Supabase)
se = rd(glob.glob(os.path.join(A, f'supabaseExpeditions-*{NEW}.js'))[0])
j0 = se.index('if(!a&&s)return{expedition:o(s),error:null};console.warn("[Trekko] UPDATE failed, falling back to delete+insert:"')
j1 = se.index('{expedition:o(m),error:null}}', j0) + len('{expedition:o(m),error:null}}')
patch('supabaseExpeditions', [
    ('const{data:s,error:a}=await t.from("enrollments").select("id").eq("expedition_id",e).neq("status","cancelled").maybeSingle();'
     'return a?l(a)?(await c()).includes(e):(console.error("[Trekko] sbIsEnrolled:",a.message),!1):!!s}',
     'const{data:s,error:a}=await t.from("enrollments").select("id,status").eq("expedition_id",e).eq("user_id",r).neq("status","cancelled").maybeSingle();'
     'return a?l(a)?(await c()).includes(e):(console.error("[Trekko] sbIsEnrolled:",a.message),!1):(window.__trekkoPay?.remember(e,s?.status||null),!!s)}'),
    (se[j0:j1],
     'return!a&&s?{expedition:o(s),error:null}:(console.error("[Trekko] sbUpdateExpedition:",a?.message),'
     '{expedition:null,error:a?.message||"Não foi possível salvar a expedição"})}'),
])

# ── Minhas Reservas
patch('Reservations', [
    ('no_show:{label:"Não Compareceu",variant:"destructive",icon:e.jsx(n,{className:"w-3 h-3"})}',
     'no_show:{label:"Não Compareceu",variant:"destructive",icon:e.jsx(n,{className:"w-3 h-3"})},'
     'confirmed:{label:"Confirmada",variant:"default",icon:e.jsx(u,{className:"w-3 h-3"})},'
     'refund_pending:{label:"Reembolso em andamento",variant:"secondary",icon:e.jsx(G,{className:"w-3 h-3"})},'
     'in_dispute:{label:"Em contestação",variant:"outline",icon:e.jsx(G,{className:"w-3 h-3"})},'
     'completed:{label:"Concluída",variant:"secondary",icon:e.jsx(u,{className:"w-3 h-3"})},'
     'expired:{label:"PIX expirado",variant:"secondary",icon:e.jsx(n,{className:"w-3 h-3"})},'
     'cancelled_no_refund:{label:"Cancelada sem reembolso",variant:"destructive",icon:e.jsx(n,{className:"w-3 h-3"})}'),
    ('["pending_payment","paid"].includes(s.status)&&e.jsxs(E,{', '(s.canCancel??["pending_payment","paid"].includes(s.status))&&e.jsxs(E,{'),
    ('e.jsx($,{children:s.status==="paid"?e.jsxs(e.Fragment,{children:["Sua reserva será cancelada e o reembolso será processado de acordo com nossa política de cancelamento:",'
     'e.jsxs("ul",{className:"list-disc list-inside mt-2 space-y-1",children:[e.jsx("li",{children:"Até 7 dias antes: reembolso integral"}),'
     'e.jsx("li",{children:"3-7 dias antes: reembolso de 50%"}),e.jsx("li",{children:"Menos de 3 dias: sem reembolso"})]})]}):"Tem certeza que deseja cancelar esta reserva?"})',
     'e.jsx($,{children:window.__trekkoPay?window.__trekkoPay.refundText(s):"Tem certeza que deseja cancelar esta reserva?"})'),
    ('e.jsx(a,{variant:"outline",size:"sm",asChild:!0,children:e.jsx(h,{href:`/trilha/${s.trail?.id}`,children:"Ver Trilha"})}),',
     'e.jsx(a,{variant:"outline",size:"sm",asChild:!0,children:e.jsx(h,{href:`/trilha/${s.trail?.id}`,children:"Ver Trilha"})}),'
     's.canPay&&e.jsx(a,{size:"sm",onClick:()=>window.__trekkoPay?.resume(s.id).then(()=>C()),children:"Pagar com PIX"}),'
     's.canContest&&e.jsx(a,{variant:"outline",size:"sm",onClick:()=>window.__trekkoPay?.contest(s).then(()=>C()),children:"Contestar"}),'),
    ('s.expedition?.meetingPoint&&s.status==="paid"&&', 's.expedition?.meetingPoint&&["paid","confirmed","completed","in_dispute"].includes(s.status)&&'),
    ('e.jsxs("div",{className:"flex gap-2 mt-4",children:[',
     's.status==="pending_payment"&&s.payment?.holdExpiresAt&&e.jsx("p",{className:"text-sm text-amber-700 mt-4",children:"Pague o PIX até "+'
     'new Date(s.payment.holdExpiresAt).toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"})+" para garantir a vaga."}),'
     's.payment?.refundValue&&e.jsx("p",{className:"text-sm text-muted-foreground mt-4",children:(s.status==="refunded"?"Reembolsado por PIX: R$ ":"Reembolso por PIX em andamento: R$ ")+'
     'Number(s.payment.refundValue).toFixed(2).replace(".",",")}),'
     'e.jsxs("div",{className:"flex flex-wrap gap-2 mt-4",children:['),
    ('Sua reserva foi confirmada com sucesso. Você receberá um email com os detalhes.', 'Sua reserva foi confirmada. Os detalhes estão abaixo.'),
])

# ── Perfil (painel do guia)
pf = rd(glob.glob(os.path.join(A, f'Profile-*{NEW}.js'))[0])
patch('Profile', [
    # Dados PIX: estados, edição, chave aleatória e CNPJ alfanumérico
    ('[I,M]=r.useState(!1),$=N.useUtils(),{data:P,isLoading:_}=N.guides.getMyVerification.useQuery(),g=N.guides.savePixData.useMutation({onSuccess:()=>{$.guides.getMyVerification.invalidate(),c.success("Dados PIX salvos com sucesso!"),s?.()}',
     '[I,M]=r.useState(!1),[__ed,__sed]=r.useState(!1),$=N.useUtils(),{data:P,isLoading:_}=N.guides.getMyVerification.useQuery(),g=N.guides.savePixData.useMutation({onSuccess:()=>{__sed(!1),$.guides.getMyVerification.invalidate(),c.success("Dados PIX salvos. O Trekko confere a titularidade antes do primeiro repasse."),s?.()}'),
    ('k=n=>n.replace(/\\D/g,"").slice(0,14)', 'k=n=>n.toUpperCase().replace(/[^0-9A-Z]/g,"").slice(0,14)'),
    ('K=()=>{const n=a.replace(/\\D/g,""),Y=j.replace(/\\D/g,"")', 'K=()=>{const n=a.toUpperCase().replace(/[^0-9A-Z]/g,""),Y=j.toUpperCase().replace(/[^0-9A-Z]/g,"")'),
    ('documentNumber:a.replace(/\\D/g,""),pixKeyType:d,pixKey:d==="email"?j:j.replace(/\\D/g,"")',
     'documentNumber:a.toUpperCase().replace(/[^0-9A-Z]/g,""),pixKeyType:d,pixKey:d==="email"||d==="random"?j.trim():j.toUpperCase().replace(/[^0-9A-Z]/g,"")'),
    ('P?.pixKey&&P?.pixKeyVerified?e.jsxs(C,{children:[e.jsxs(V,{children:[e.jsxs(B,{className:"flex items-center gap-2",children:[e.jsx(je,{className:"w-5 h-5 text-green-600"}),"Dados PIX Configurados"]}),e.jsx(G,{children:"Seus dados para recebimento via PIX estão configurados"})]})',
     'P?.pixKey&&!__ed?e.jsxs(C,{children:[e.jsxs(V,{children:[e.jsxs(B,{className:"flex items-center gap-2",children:[e.jsx(je,{className:"w-5 h-5 "+(P.pixKeyStatus==="active"?"text-green-600":"text-amber-500")}),'
     'P.pixKeyStatus==="active"?"Dados PIX aprovados":P.pixKeyStatus==="inactive"?"Dados PIX recusados":"Dados PIX em análise"]}),'
     'e.jsx(G,{children:P.pixKeyStatus==="active"?"Os repasses vão para esta chave.":P.pixKeyStatus==="inactive"?(P.reviewNote||"Atualize os dados PIX."):'
     'P.complete?"O Trekko confere a titularidade antes do primeiro repasse.":"Faltam dados: clique em Atualizar Dados PIX e preencha CPF/CNPJ, titular e os termos."})]})'),
    ('onClick:()=>{o(P.documentNumber||""),m(""),p(P.pixKeyHolderName||"")}',
     'onClick:()=>{t(P.documentType||"cpf"),o(P.documentType==="cnpj"?k(P.documentNumber||""):R(P.documentNumber||"")),u(P.pixKeyType||"cpf"),m(""),p(P.pixKeyHolderName||""),__sed(!0)}'),
    # aviso do painel financeiro
    ('e.jsx("h4",{className:"font-medium text-amber-800",children:"Configure seus dados PIX"}),e.jsx("p",{className:"text-sm text-amber-700",children:"Para receber os repasses das suas expedições, você precisa configurar seus dados bancários e aceitar os termos de intermediação."})',
     'e.jsx("h4",{className:"font-medium text-amber-800",children:t?.pixKey?"Dados PIX pendentes":"Configure seus dados PIX"}),'
     'e.jsx("p",{className:"text-sm text-amber-700",children:t?.pixKey?(t?.complete?"Seus dados PIX estão em análise pelo Trekko. Os repasses saem depois da aprovação.":"Complete seus dados PIX (CPF/CNPJ, titular e aceite dos termos) na aba Dados PIX."):'
     '"Para receber os repasses das suas expedições, cadastre sua chave PIX e aceite os termos de intermediação na aba Dados PIX."})'),
    # reservas do guia: estados novos
    ('case"refunded":return e.jsx(D,{variant:"outline",className:"bg-gray-50 text-gray-700 border-gray-200",children:"Reembolsada"});default:',
     'case"refunded":return e.jsx(D,{variant:"outline",className:"bg-gray-50 text-gray-700 border-gray-200",children:"Reembolsada"});'
     'case"free":return e.jsx(D,{variant:"outline",className:"bg-gray-50 text-gray-700 border-gray-200",children:"Inscrição gratuita"});'
     'case"retained":return e.jsx(D,{variant:"outline",className:"bg-amber-50 text-amber-700 border-amber-200",children:"Desistência sem reembolso"});default:'),
    # repasses: expedição e motivo
    ('e.jsxs("span",{className:"font-medium",children:["Repasse #",a.id]})', 'e.jsxs("span",{className:"font-medium",children:[a.expeditionTitle||"Repasse"," · #",a.id]})'),
    ('e.jsxs("p",{className:"text-sm text-muted-foreground",children:["PIX: ",a.pixKeyType==="email"?a.pixKey:"•••••"+a.pixKey?.slice(-4)]}),',
     'e.jsxs("p",{className:"text-sm text-muted-foreground",children:["PIX: ",a.pixKeyType==="email"?a.pixKey:"•••••"+a.pixKey?.slice(-4)]}),'
     'a.statusDetail&&e.jsx("p",{className:"text-xs text-amber-700",children:a.statusDetail}),'),
    # datas: grava ao meio-dia de Brasília (antes, 00:00 UTC aparecia como o dia anterior)
    ('startDate:new Date(m).toISOString(),endDate:p?new Date(p).toISOString():void 0',
     'startDate:new Date(m+"T12:00:00-03:00").toISOString(),endDate:p?new Date(p+"T12:00:00-03:00").toISOString():void 0'),
    ('startDate:new Date(u).toISOString(),endDate:m?new Date(m).toISOString():null',
     'startDate:new Date(u+"T12:00:00-03:00").toISOString(),endDate:m?new Date(m+"T12:00:00-03:00").toISOString():null'),
    ('if(R(!1),K||!x){console.error(K),c.error("Não foi possível atualizar a expedição.");return}',
     'if(R(!1),K||!x){console.error(K),c.error(K||"Não foi possível atualizar a expedição.");return}'),
    # textos do painel: tarifa do PIX no Mercado Pago e tipo de chave legível
    ('e.jsx("strong",{children:"Taxas do gateway:"})," Descontadas automaticamente pelo Mercado Pago"',
     'e.jsx("strong",{children:"Tarifa do PIX no Mercado Pago:"})," 0,99% de cada PIX recebido, descontada do repasse"'),
    ('e.jsx("p",{className:"font-medium capitalize",children:P.pixKeyType})',
     'e.jsx("p",{className:"font-medium",children:({cpf:"CPF",cnpj:"CNPJ",email:"E-mail",phone:"Celular",random:"Chave aleatória"})[P.pixKeyType]||P.pixKeyType})'),
    # remover: com pagamento, cancela e reembolsa
    ('const j=async()=>{{await We(s.id)?',
     'const j=async()=>{{const __r=await(window.__trekkoPay?window.__trekkoPay.removeExpedition(s):"fallback");if(__r!=="fallback")return;await We(s.id)?'),
])

# ── páginas internas antigas (fora do alcance do app, mas sem citar provedores que não são usados)
patch('Privacy', [('nossos provedores de pagamento (Stripe e/ou Mercado Pago)', 'nosso provedor de pagamento (Mercado Pago)'),
                  ('com provedores de pagamento (Stripe e Mercado Pago)', 'com o provedor de pagamento (Mercado Pago)')])
patch('Terms', [('provedores de pagamento terceirizados (Stripe e/ou Mercado Pago)', 'provedor de pagamento terceirizado (Mercado Pago, por PIX)')])

# ── páginas do app: módulo de pagamento antes do app (troca a versão em uso, CUR, pela nova)
for page in ('index.html', '404.html', 'guias/index.html'):
    p = os.path.join(ROOT, page)
    s = rd(p)
    tag = f'<script type="module" crossorigin src="/assets/index-DSKK19TW{CUR}.js"></script>'
    assert s.count(tag) == 1, (page, s.count(tag))
    old_pay = re.findall(r'<script type="module" crossorigin src="/assets/trekko-pay-c12\d\d[a-z0-9]+\.js"></script>\n\s*', s)
    assert len(old_pay) <= 1, (page, old_pay)
    if old_pay:
        s = s.replace(old_pay[0], '')
    s = s.replace(tag, f'<script type="module" crossorigin src="/assets/{PAY}"></script>\n    ' + tag.replace(CUR, NEW))
    s = s.replace(f'{CUR}.js', f'{NEW}.js')
    assert s.count(PAY) == 1 and f'{CUR}.js' not in s, page
    wr(p, s)
print('app', OLD, '->', NEW, '+', PAY, '(em uso antes:', CUR + ')')
