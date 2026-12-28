-- 008 · Administração do Trekko
-- Equipe com papéis, caixa de mensagens, perfis de guia ativados, chaves PIX, contestações, repasses e registro de ações.
-- Tudo passa por funções public.adm_*, que conferem o papel de quem chama; as tabelas ficam fechadas para o navegador.
-- Depende de 004 (billing) e 006 (forms). Ainda não aplicada em produção.
--
-- Primeiro acesso, no SQL Editor:  select adm.definir_papel('pessoa@exemplo.com', 'admin');

create schema if not exists adm;
revoke all on schema adm from public;

create table adm.equipe (
  user_id uuid primary key references auth.users (id) on delete cascade,
  papel text not null check (papel in ('admin', 'atendimento', 'financeiro')),
  criado_em timestamptz not null default now()
);
create table adm.registro (
  id bigint generated always as identity primary key,
  em timestamptz not null default now(), user_id uuid, acao text not null, alvo text, dados jsonb
);
alter table adm.equipe enable row level security;
alter table adm.registro enable row level security;

-- Perfil preenchido pelo próprio guia. Fica separado da cópia do CADASTUR e sobrevive a qualquer importação.
-- Titularidade, moderação e visibilidade são decisões independentes; o perfil só aparece quando as três permitem.
create table adm.perfis_guia (
  id bigint generated always as identity primary key,
  numero text not null check (numero ~ '^[0-9]{5,14}$'),
  chave text generated always as (ltrim(numero, '0')) stored unique,
  user_id uuid references auth.users (id) on delete set null,
  mensagem_id bigint references forms.mensagens (id) on delete set null,
  nome text not null, uf text, cidade text, regiao text, bio text, trilhas text, especialidades text[] not null default '{}',
  whatsapp text, instagram text, site text check (site is null or site ~ '^https?://'),
  titularidade text not null default 'em_analise' check (titularidade in ('em_analise', 'confirmada', 'recusada')),
  moderacao text not null default 'pendente' check (moderacao in ('pendente', 'aprovada', 'recusada')),
  visivel boolean not null default false,
  mostrar_contato boolean not null default false,
  nota text, criado_em timestamptz not null default now(), atualizado_em timestamptz not null default now()
);
alter table adm.perfis_guia enable row level security;

create or replace function adm.quem() returns uuid language sql stable set search_path = '' as $$
  select nullif(nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub', '')::uuid;
$$;
create or replace function adm.exige(variadic p_papeis text[] default '{}') returns text language plpgsql stable security definer set search_path = '' as $$
declare v text;
begin
  select papel into v from adm.equipe where user_id = adm.quem();
  if v is null or not (v = 'admin' or v = any (p_papeis)) then
    raise exception 'Sua conta não tem permissão para esta área.' using errcode = '42501';
  end if;
  return v;
end $$;
create or replace function adm.anotar(p_acao text, p_alvo text, p_dados jsonb default null) returns void language sql security definer set search_path = '' as $$
  insert into adm.registro (user_id, acao, alvo, dados) values (adm.quem(), p_acao, p_alvo, p_dados);
$$;
-- As travas de 004 tratam qualquer chamada do site como não autorizada e devolvem a chave PIX para "pending" sem avisar.
-- Depois de conferido o papel, a decisão roda como servidor e o papel original volta em seguida.
create or replace function adm.agir_como(p_role text) returns void language sql set search_path = '' as $$
  select set_config('request.jwt.claims', (coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb || jsonb_build_object('role', p_role))::text, true);
$$;
create or replace function adm.definir_papel(p_email text, p_papel text) returns text language plpgsql security definer set search_path = '' as $$
declare v uuid;
begin
  select id into v from auth.users where lower(email) = lower(trim(p_email));
  if v is null then raise exception 'Não existe conta com este e-mail. A pessoa precisa criar a conta antes.'; end if;
  if coalesce(p_papel, '') <> 'admin' and exists (select 1 from adm.equipe where user_id = v and papel = 'admin')
     and (select count(*) from adm.equipe where papel = 'admin') = 1 then
    raise exception 'Esta é a única conta de administrador. Promova outra pessoa antes.';
  end if;
  if p_papel is null then
    delete from adm.equipe where user_id = v;
  else
    insert into adm.equipe (user_id, papel) values (v, p_papel) on conflict (user_id) do update set papel = excluded.papel;
  end if;
  perform adm.anotar('equipe', p_email, jsonb_build_object('papel', p_papel));
  return case when p_papel is null then 'Acesso retirado.' else 'Acesso definido.' end;
end $$;

-- ─── Painel ─────────────────────────────────────────────────────────────────
create or replace function public.adm_painel() returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare v text := adm.exige('atendimento', 'financeiro');
begin
  return jsonb_build_object('papel', v,
    'mensagens_novas', (select count(*) from forms.mensagens where status = 'nova'),
    'pedidos_de_dados', (select count(*) from forms.mensagens where status = 'nova' and tipo = 'dados'),
    'pedido_mais_antigo', (select min(criada_em) from forms.mensagens where status = 'nova' and tipo = 'dados'),
    'avisos_parados', (select count(*) from forms.mensagens where aviso in ('falhou', 'desistiu')),
    'perfis_em_analise', (select count(*) from adm.perfis_guia where titularidade = 'em_analise' or moderacao = 'pendente'),
    'chaves_pendentes', (select count(*) from public.guide_pix_keys where pix_key_status = 'pending' and accepted_terms_at is not null),
    'contestacoes_abertas', (select count(*) from billing.disputes where status = 'open'),
    'repasses_com_problema', (select count(*) from billing.payouts where status in ('failed', 'blocked', 'review')),
    'reembolsos_com_erro', (select count(*) from billing.charges where refund_error is not null and refund_status is distinct from 'done'),
    'rotina_pagamentos', (select max(started_at) from billing.routine_runs));
end $$;

-- ─── Mensagens ──────────────────────────────────────────────────────────────
create or replace function public.adm_mensagens(p_status text default 'nova', p_tipo text default null) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
begin
  perform adm.exige('atendimento');
  return coalesce((select jsonb_agg(to_jsonb(m)) from (
    select id, tipo, nome, email, assunto, campos, pagina, status, aviso, criada_em from forms.mensagens
     where (p_status is null or status = p_status) and (p_tipo is null or tipo = p_tipo) order by criada_em desc limit 200) m), '[]');
end $$;
create or replace function public.adm_mensagem_marcar(p_id bigint, p_status text) returns jsonb language plpgsql security definer set search_path = '' as $$
begin
  perform adm.exige('atendimento');
  if p_status not in ('nova', 'respondida', 'arquivada', 'spam') then raise exception 'Situação inválida.'; end if;
  update forms.mensagens set status = p_status, atualizada_em = now() where id = p_id;
  if not found then raise exception 'Mensagem não encontrada.'; end if;
  perform adm.anotar('mensagem', p_id::text, jsonb_build_object('status', p_status));
  return jsonb_build_object('ok', true);
end $$;

-- ─── Perfis de guia ─────────────────────────────────────────────────────────
create or replace function public.adm_perfis() returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  perform adm.exige('atendimento');
  return coalesce((select jsonb_agg(to_jsonb(p) - 'user_id' order by p.atualizado_em desc) from adm.perfis_guia p), '[]');
end $$;
-- Abre um perfil a partir do pedido de ativação. Nada fica público neste passo.
create or replace function public.adm_perfil_do_pedido(p_mensagem bigint) returns jsonb language plpgsql security definer set search_path = '' as $$
declare m forms.mensagens; c jsonb; n text; v bigint;
begin
  perform adm.exige('atendimento');
  select * into m from forms.mensagens where id = p_mensagem and tipo = 'ativar_perfil';
  if not found then raise exception 'Pedido de ativação não encontrado.'; end if;
  c := m.campos; n := regexp_replace(coalesce(c ->> 'cadastur_numero', ''), '[^0-9]', '', 'g');
  if n !~ '^[0-9]{5,14}$' then raise exception 'O pedido não traz um número de CADASTUR válido. Responda à pessoa antes de abrir o perfil.'; end if;
  if exists (select 1 from adm.perfis_guia where chave = ltrim(n, '0')) then raise exception 'Já existe um perfil com este número de CADASTUR.'; end if;
  insert into adm.perfis_guia (numero, mensagem_id, nome, uf, cidade, regiao, bio, trilhas, especialidades, whatsapp, instagram, site)
  values (n, m.id, m.nome, c ->> 'estado', c ->> 'cidade', c ->> 'regiao', c ->> 'descricao', c ->> 'trilhas',
          coalesce((select array_agg(x) from jsonb_array_elements_text(case jsonb_typeof(c -> 'especialidades') when 'array' then c -> 'especialidades' else '[]' end) x), '{}'),
          c ->> 'whatsapp', nullif(c ->> 'instagram', ''), case when c ->> 'site' ~ '^https?://' then c ->> 'site' end)
  returning id into v;
  perform adm.anotar('perfil_aberto', v::text, jsonb_build_object('mensagem', p_mensagem));
  return jsonb_build_object('ok', true, 'id', v);
end $$;
create or replace function public.adm_perfil_salvar(p_id bigint, p_dados jsonb) returns jsonb language plpgsql security definer set search_path = '' as $$
declare a adm.perfis_guia;
begin
  perform adm.exige('atendimento');
  update adm.perfis_guia set
    nome = coalesce(nullif(trim(p_dados ->> 'nome'), ''), nome), cidade = coalesce(p_dados ->> 'cidade', cidade), regiao = coalesce(p_dados ->> 'regiao', regiao),
    bio = coalesce(p_dados ->> 'bio', bio), trilhas = coalesce(p_dados ->> 'trilhas', trilhas),
    titularidade = coalesce(p_dados ->> 'titularidade', titularidade), moderacao = coalesce(p_dados ->> 'moderacao', moderacao),
    visivel = coalesce((p_dados ->> 'visivel')::boolean, visivel), mostrar_contato = coalesce((p_dados ->> 'mostrar_contato')::boolean, mostrar_contato),
    nota = coalesce(p_dados ->> 'nota', nota), atualizado_em = now()
   where id = p_id returning * into a;
  if not found then raise exception 'Perfil não encontrado.'; end if;
  if a.visivel and (a.titularidade <> 'confirmada' or a.moderacao <> 'aprovada') then
    raise exception 'Para aparecer no site, o perfil precisa de titularidade confirmada e conteúdo aprovado.';
  end if;
  perform adm.anotar('perfil', p_id::text, p_dados - 'bio' - 'trilhas');
  return jsonb_build_object('ok', true);
end $$;
create or replace function public.adm_perfil_excluir(p_id bigint) returns jsonb language plpgsql security definer set search_path = '' as $$
begin
  perform adm.exige('atendimento');
  delete from adm.perfis_guia where id = p_id;
  if not found then raise exception 'Perfil não encontrado.'; end if;
  perform adm.anotar('perfil_excluido', p_id::text);
  return jsonb_build_object('ok', true);
end $$;
-- Única leitura aberta ao público: devolve só o que o guia pediu para mostrar
create or replace function public.perfil_publico(p_numero text) returns jsonb language sql stable security definer set search_path = '' as $$
  select jsonb_build_object('nome', nome, 'uf', uf, 'cidade', cidade, 'regiao', regiao, 'bio', bio, 'trilhas', trilhas, 'especialidades', especialidades,
         'whatsapp', case when mostrar_contato then whatsapp end, 'instagram', case when mostrar_contato then instagram end, 'site', case when mostrar_contato then site end)
    from adm.perfis_guia
   where chave = ltrim(regexp_replace(p_numero, '[^0-9]', '', 'g'), '0') and titularidade = 'confirmada' and moderacao = 'aprovada' and visivel;
$$;

-- ─── Pagamentos ─────────────────────────────────────────────────────────────
create or replace function public.adm_financeiro() returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  perform adm.exige('financeiro');
  return jsonb_build_object(
    'chaves', coalesce((select jsonb_agg(to_jsonb(x)) from (select * from billing.painel_chaves_pix limit 200) x), '[]'),
    'contestacoes', coalesce((select jsonb_agg(to_jsonb(x)) from (select * from billing.painel_contestacoes limit 200) x), '[]'),
    'repasses', coalesce((select jsonb_agg(to_jsonb(x)) from (select * from billing.painel_repasses limit 200) x), '[]'),
    'cobrancas', coalesce((select jsonb_agg(to_jsonb(x)) from (select * from billing.painel_cobrancas limit 200) x), '[]'));
end $$;
create or replace function public.adm_chave_decidir(p_user uuid, p_aprovar boolean, p_nota text default null) returns text language plpgsql security definer set search_path = '' as $$
declare r text;
begin
  perform adm.exige('financeiro');
  if not p_aprovar and length(trim(coalesce(p_nota, ''))) < 5 then raise exception 'Escreva o motivo da recusa: o guia vai ler.'; end if;
  perform adm.agir_como('service_role');
  r := case when p_aprovar then billing.aprovar_chave_pix(p_user, p_nota) else billing.recusar_chave_pix(p_user, p_nota) end;
  perform adm.agir_como('authenticated');
  perform adm.anotar('chave_pix', p_user::text, jsonb_build_object('aprovada', p_aprovar, 'nota', p_nota));
  return r;
end $$;
create or replace function public.adm_contestacao_resolver(p_id bigint, p_decisao text, p_nota text) returns text language plpgsql security definer set search_path = '' as $$
declare r text;
begin
  perform adm.exige('financeiro');
  if length(trim(coalesce(p_nota, ''))) < 5 then raise exception 'Escreva o que motivou a decisão.'; end if;
  perform adm.agir_como('service_role');
  r := billing.resolver_contestacao(p_id, p_decisao, p_nota);
  perform adm.agir_como('authenticated');
  perform adm.anotar('contestacao', p_id::text, jsonb_build_object('decisao', p_decisao, 'nota', p_nota));
  return r;
end $$;

-- ─── Equipe e registro ──────────────────────────────────────────────────────
create or replace function public.adm_equipe() returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  perform adm.exige();
  return jsonb_build_object(
    'pessoas', coalesce((select jsonb_agg(jsonb_build_object('email', u.email, 'papel', e.papel, 'desde', e.criado_em) order by e.criado_em) from adm.equipe e join auth.users u on u.id = e.user_id), '[]'),
    'registro', coalesce((select jsonb_agg(to_jsonb(r)) from (select r.em, u.email, r.acao, r.alvo, r.dados from adm.registro r left join auth.users u on u.id = r.user_id order by r.id desc limit 100) r), '[]'));
end $$;
create or replace function public.adm_equipe_definir(p_email text, p_papel text) returns text language plpgsql security definer set search_path = '' as $$
begin
  perform adm.exige();
  return adm.definir_papel(p_email, nullif(p_papel, ''));
end $$;

do $$ declare f regprocedure; begin
  for f in select p.oid::regprocedure from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where (n.nspname = 'public' and (p.proname like 'adm\_%' or p.proname = 'perfil_publico')) or n.nspname = 'adm' loop
    execute format('revoke all on function %s from public, anon, authenticated', f);
    if f::text like 'adm\_%' or f::text like 'public.adm\_%' then execute format('grant execute on function %s to authenticated', f); end if;
  end loop;
  grant execute on function public.perfil_publico(text) to anon, authenticated;
end $$;
