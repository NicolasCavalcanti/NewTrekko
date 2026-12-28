-- 006 · Formulários do site (contato, ativação de perfil, pedidos sobre dados)
--
-- ATENÇÃO: RECONSTRUÇÃO. A versão que está em produção foi aplicada pelo SQL Editor em 10/12/2026 e o arquivo
-- original não chegou ao GitHub. Este arquivo foi reescrito a partir da documentação para que um ambiente novo
-- possa ser montado do zero. NÃO rode em produção: antes, exporte o esquema `forms` de lá e compare
-- (docs/operacao/banco-e-funcoes.md).

create schema if not exists forms;
revoke all on schema forms from public;

create table forms.settings (
  id boolean primary key default true check (id),
  notify_to text not null default 'contato@trekko.com.br',
  notify_from text not null default 'Site Trekko <site@avisos.trekko.com.br>',
  avisos_ligados boolean not null default true,
  ip_salt text not null default gen_random_uuid()::text,
  limite_hora_ip integer not null default 5,
  limite_dia_ip integer not null default 20,
  limite_dia_email integer not null default 10
);
insert into forms.settings default values;

create table forms.mensagens (
  id bigint generated always as identity primary key,
  tipo text not null check (tipo in ('contato', 'ativar_perfil', 'dados')),
  nome text not null, email text not null, assunto text not null,
  campos jsonb not null default '{}', pagina text, ip_hash text, agente text,
  status text not null default 'nova' check (status in ('nova', 'respondida', 'arquivada', 'spam')),
  aviso text not null default 'pendente' check (aviso in ('pendente', 'enviando', 'enviado', 'falhou', 'desistiu')),
  aviso_tentativas integer not null default 0, aviso_proxima timestamptz not null default now(),
  aviso_chave uuid not null default gen_random_uuid(), aviso_erro text, aviso_resend_id text, avisado_em timestamptz,
  criada_em timestamptz not null default now(), atualizada_em timestamptz not null default now()
);
create index mensagens_ip on forms.mensagens (ip_hash, criada_em);
create index mensagens_email on forms.mensagens (lower(email), criada_em);
create index mensagens_aviso on forms.mensagens (aviso_proxima) where aviso in ('pendente', 'enviando', 'falhou');
alter table forms.settings enable row level security;
alter table forms.mensagens enable row level security;

create or replace function public.svc_form_submit(p_tipo text, p_nome text, p_email text, p_assunto text, p_campos jsonb, p_pagina text, p_ip text, p_agente text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  c forms.settings; v_ip text; v_id bigint;
begin
  select * into c from forms.settings;
  if p_tipo not in ('contato', 'ativar_perfil', 'dados') or length(trim(coalesce(p_nome, ''))) < 2
     or coalesce(p_email, '') !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    return jsonb_build_object('ok', false, 'code', 'invalido');
  end if;
  v_ip := encode(sha256(convert_to(c.ip_salt || '|' || coalesce(p_ip, ''), 'UTF8')), 'hex');
  perform pg_advisory_xact_lock(hashtextextended(v_ip, 0));
  -- Clique duplo ou reenvio em 10 minutos: devolve a mensagem que já existe
  select id into v_id from forms.mensagens
   where tipo = p_tipo and lower(email) = lower(p_email) and campos = p_campos and criada_em > now() - interval '10 minutes' limit 1;
  if v_id is not null then return jsonb_build_object('ok', true, 'id', v_id, 'repetida', true); end if;
  if (select count(*) from forms.mensagens where ip_hash = v_ip and criada_em > now() - interval '1 hour') >= c.limite_hora_ip
     or (select count(*) from forms.mensagens where ip_hash = v_ip and criada_em > now() - interval '1 day') >= c.limite_dia_ip
     or (select count(*) from forms.mensagens where lower(email) = lower(p_email) and criada_em > now() - interval '1 day') >= c.limite_dia_email then
    return jsonb_build_object('ok', false, 'code', 'limite');
  end if;
  insert into forms.mensagens (tipo, nome, email, assunto, campos, pagina, ip_hash, agente)
  values (p_tipo, trim(p_nome), trim(p_email), left(p_assunto, 200), p_campos, left(p_pagina, 300), v_ip, left(p_agente, 300)) returning id into v_id;
  return jsonb_build_object('ok', true, 'id', v_id);
end $$;

create or replace function public.svc_form_notices_claim(p_limite integer default 10)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare c forms.settings; v jsonb;
begin
  select * into c from forms.settings;
  if not c.avisos_ligados then return '[]'::jsonb; end if;
  with fila as (
    select id from forms.mensagens
     where aviso in ('pendente', 'enviando', 'falhou') and aviso_proxima <= now() and status <> 'spam'
     order by id limit least(p_limite, 50) for update skip locked
  ), pego as (
    update forms.mensagens m set aviso = 'enviando', aviso_tentativas = m.aviso_tentativas + 1,
           aviso_proxima = now() + least(interval '15 minutes' * power(2, m.aviso_tentativas), interval '6 hours')
      from fila where m.id = fila.id returning m.*
  )
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'tipo', tipo, 'nome', nome, 'email', email, 'assunto', assunto, 'campos', campos,
         'pagina', pagina, 'chave', aviso_chave, 'para', c.notify_to, 'de', c.notify_from, 'criada_em', criada_em)), '[]'::jsonb) into v from pego;
  return v;
end $$;

create or replace function public.svc_form_notice_result(p_id bigint, p_ok boolean, p_resend_id text, p_erro text, p_definitivo boolean default false)
returns void language sql security definer set search_path = '' as $$
  update forms.mensagens set
    aviso = case when p_ok then 'enviado' when aviso_tentativas >= 10 then 'desistiu' else 'falhou' end,
    avisado_em = case when p_ok then now() end, aviso_resend_id = coalesce(p_resend_id, aviso_resend_id), aviso_erro = left(p_erro, 500),
    -- Recusa definitiva pede chave nova; falha de rede reaproveita a mesma, para nunca mandar o aviso em dobro
    aviso_chave = case when p_definitivo then gen_random_uuid() else aviso_chave end
  where id = p_id;
$$;

create or replace function public.svc_form_health() returns jsonb language sql security definer set search_path = '' as $$
  select jsonb_build_object('ok', true, 'avisos_ligados', (select avisos_ligados from forms.settings),
    'avisos_pendentes', (select count(*) from forms.mensagens where aviso in ('pendente', 'enviando', 'falhou')));
$$;

do $$ declare f text; begin
  foreach f in array array['svc_form_submit(text,text,text,text,jsonb,text,text,text)', 'svc_form_notices_claim(integer)', 'svc_form_notice_result(bigint,boolean,text,text,boolean)', 'svc_form_health()'] loop
    execute format('revoke all on function public.%s from public, anon, authenticated', f);
    execute format('grant execute on function public.%s to service_role', f);
  end loop;
end $$;

create or replace view forms.caixa as
  select id, criada_em, tipo, status, nome, email, assunto, aviso from forms.mensagens order by (status = 'nova') desc, criada_em desc;
create or replace function forms.marcar(p_id bigint, p_status text) returns text language sql set search_path = '' as $$
  update forms.mensagens set status = p_status, atualizada_em = now() where id = p_id returning format('Mensagem %s: %s', id, status);
$$;
create or replace function forms.reenviar_avisos() returns integer language sql set search_path = '' as $$
  with x as (update forms.mensagens set aviso = 'pendente', aviso_tentativas = 0, aviso_proxima = now(), aviso_chave = gen_random_uuid()
              where aviso in ('falhou', 'desistiu') returning 1) select count(*)::int from x;
$$;
