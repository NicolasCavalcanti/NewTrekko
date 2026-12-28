-- 006 · Formulários do site (contato, ativação de perfil, pedidos sobre dados)
--
-- Em produção desde 10/12/2026, aplicada pelo SQL Editor. Este arquivo foi refeito em 28/12/2026 a partir do banco
-- de produção (colunas, regras, índices, visão e corpo das funções iguais). Serve para montar um ambiente novo:
-- não rode de novo em produção.

create schema if not exists forms;
revoke all on schema forms from public;

create table forms.settings (
  id boolean primary key default true check (id),
  notify_to text not null default 'contato@trekko.com.br',
  notify_from text not null default 'Site Trekko <site@avisos.trekko.com.br>',
  avisos_ligados boolean not null default true,
  ip_salt text not null default gen_random_uuid()::text,
  limite_ip_hora integer not null default 5,
  limite_ip_dia integer not null default 20,
  limite_email_dia integer not null default 10,
  updated_at timestamptz not null default now()
);
insert into forms.settings default values;

create table forms.mensagens (
  id bigint generated always as identity primary key,
  tipo text not null check (tipo in ('contato', 'ativar_perfil', 'dados')),
  nome text not null check (char_length(nome) >= 2 and char_length(nome) <= 200),
  email text not null check (char_length(email) >= 5 and char_length(email) <= 254),
  assunto text check (char_length(assunto) <= 200),
  campos jsonb not null default '{}'::jsonb check (jsonb_typeof(campos) = 'object'),
  pagina text check (char_length(pagina) <= 300),
  ip_hash text,
  agente text,
  status text not null default 'nova' check (status in ('nova', 'respondida', 'arquivada', 'spam')),
  aviso text not null default 'pendente' check (aviso in ('pendente', 'enviando', 'enviado', 'falhou', 'desistiu')),
  aviso_tentativas integer not null default 0,
  aviso_proxima timestamptz not null default now(),
  aviso_chave text,
  aviso_erro text,
  aviso_id text,
  aviso_em timestamptz,
  criada_em timestamptz not null default now()
);
create index mensagens_criada_idx on forms.mensagens (criada_em desc);
create index mensagens_ip_idx on forms.mensagens (ip_hash, criada_em);
create index mensagens_email_idx on forms.mensagens (lower(email), criada_em);
create index mensagens_aviso_idx on forms.mensagens (aviso_proxima) where aviso in ('pendente', 'enviando', 'falhou');
alter table forms.settings enable row level security;
alter table forms.mensagens enable row level security;

create or replace view forms.caixa as
  select id,
    to_char(criada_em at time zone 'America/Sao_Paulo', 'DD/MM/YYYY HH24:MI') as recebida,
    case tipo when 'contato' then 'Contato' when 'ativar_perfil' then 'Ativação de perfil' else 'Dados (LGPD)' end as formulario,
    nome, email, coalesce(campos ->> 'whatsapp', '') as whatsapp, assunto,
    left(coalesce(campos ->> 'mensagem', campos ->> 'descricao', ''), 300) as texto,
    status,
    case aviso when 'enviado' then 'e-mail enviado' when 'desistiu' then 'e-mail falhou' else 'e-mail pendente' end as aviso,
    aviso_erro
  from forms.mensagens order by id desc;

create or replace function forms.marcar(p_id bigint, p_status text) returns text
language plpgsql set search_path = forms, pg_temp as $function$
begin
  if p_status not in ('nova', 'respondida', 'arquivada', 'spam') then
    raise exception 'Use: nova, respondida, arquivada ou spam';
  end if;
  update forms.mensagens set status = p_status where id = p_id;
  if not found then raise exception 'Mensagem % não existe', p_id; end if;
  return format('Mensagem %s: %s', p_id, p_status);
end $function$;

create or replace function forms.reenviar_avisos() returns text
language plpgsql set search_path = forms, pg_temp as $function$
declare n int;
begin
  update forms.mensagens
     set aviso = 'pendente', aviso_tentativas = 0, aviso_proxima = now(), aviso_chave = null
   where aviso in ('falhou', 'desistiu', 'enviando') and status <> 'spam'
     and criada_em > now() - interval '30 days';
  get diagnostics n = row_count;
  return format('%s aviso(s) voltaram para a fila; saem na próxima rotina (até 15 min)', n);
end $function$;

create or replace function public.svc_form_submit(p_tipo text, p_nome text, p_email text, p_assunto text, p_campos jsonb, p_pagina text, p_ip text, p_agente text)
returns jsonb language plpgsql security definer set search_path = forms, pg_temp as $function$
declare
  v_cfg forms.settings;
  v_nome text := btrim(coalesce(p_nome, ''));
  v_email text := lower(btrim(coalesce(p_email, '')));
  v_campos jsonb := coalesce(p_campos, '{}'::jsonb);
  v_ip_hash text;
  v_dup bigint;
  v_id bigint;
begin
  select * into v_cfg from forms.settings where id;
  if p_tipo is null or p_tipo not in ('contato', 'ativar_perfil', 'dados') then
    return jsonb_build_object('ok', false, 'code', 'tipo');
  end if;
  if char_length(v_nome) < 2 or char_length(v_nome) > 200 then
    return jsonb_build_object('ok', false, 'code', 'nome');
  end if;
  if char_length(v_email) > 254 or v_email !~ '^[^\s@]+@[^\s@]+\.[^\s@]+$' then
    return jsonb_build_object('ok', false, 'code', 'email');
  end if;
  if jsonb_typeof(v_campos) <> 'object' or octet_length(v_campos::text) > 20000 then
    return jsonb_build_object('ok', false, 'code', 'tamanho');
  end if;

  if nullif(btrim(coalesce(p_ip, '')), '') is not null then
    v_ip_hash := encode(sha256(convert_to(v_cfg.ip_salt || '|' || btrim(p_ip), 'UTF8')), 'hex');
  end if;

  -- uma mensagem por vez por IP (evita corrida entre envios simultâneos)
  perform pg_advisory_xact_lock(hashtext('forms:' || coalesce(v_ip_hash, v_email)));

  -- mesmo envio repetido (clique duplo, nova tentativa) nos últimos 10 min: devolve o mesmo número
  select id into v_dup from forms.mensagens
   where lower(email) = v_email and tipo = p_tipo and campos = v_campos
     and criada_em > now() - interval '10 minutes'
   order by id desc limit 1;
  if v_dup is not null then
    return jsonb_build_object('ok', true, 'id', v_dup, 'duplicate', true);
  end if;

  if v_ip_hash is not null then
    if (select count(*) from forms.mensagens where ip_hash = v_ip_hash and criada_em > now() - interval '1 hour') >= v_cfg.limite_ip_hora
       or (select count(*) from forms.mensagens where ip_hash = v_ip_hash and criada_em > now() - interval '1 day') >= v_cfg.limite_ip_dia then
      return jsonb_build_object('ok', false, 'code', 'limite');
    end if;
  end if;
  if (select count(*) from forms.mensagens where lower(email) = v_email and criada_em > now() - interval '1 day') >= v_cfg.limite_email_dia then
    return jsonb_build_object('ok', false, 'code', 'limite');
  end if;

  insert into forms.mensagens (tipo, nome, email, assunto, campos, pagina, ip_hash, agente)
  values (p_tipo, v_nome, v_email, left(nullif(btrim(coalesce(p_assunto, '')), ''), 200), v_campos,
          left(nullif(btrim(coalesce(p_pagina, '')), ''), 300), v_ip_hash, left(nullif(p_agente, ''), 300))
  returning id into v_id;

  return jsonb_build_object('ok', true, 'id', v_id, 'duplicate', false);
end $function$;

create or replace function public.svc_form_notices_claim(p_id bigint default null, p_limit integer default 10)
returns jsonb language plpgsql security definer set search_path = forms, pg_temp as $function$
declare
  v_cfg forms.settings;
  v_rows jsonb;
begin
  select * into v_cfg from forms.settings where id;
  if not v_cfg.avisos_ligados then
    return jsonb_build_object('ok', true, 'ligado', false, 'items', '[]'::jsonb);
  end if;

  -- quem já tentou demais desiste (pode voltar com forms.reenviar_avisos())
  update forms.mensagens set aviso = 'desistiu'
   where aviso in ('pendente', 'enviando', 'falhou') and aviso_tentativas >= 10;

  with alvo as (
    select m.id from forms.mensagens m
     where m.aviso in ('pendente', 'enviando', 'falhou')
       and m.status <> 'spam'
       and m.criada_em > now() - interval '30 days'
       and (case when p_id is null then m.aviso_proxima <= now() else m.id = p_id and m.aviso = 'pendente' end)
     order by m.id
     limit greatest(1, least(coalesce(p_limit, 10), 50))
     for update skip locked
  ), upd as (
    update forms.mensagens m
       set aviso = 'enviando',
           aviso_tentativas = m.aviso_tentativas + 1,
           aviso_proxima = now() + least(interval '6 hours', interval '15 minutes' * power(2, m.aviso_tentativas)),
           aviso_chave = coalesce(m.aviso_chave, 'trekko-form-' || m.id || '-' || (m.aviso_tentativas + 1))
      from alvo where m.id = alvo.id
    returning m.id, m.tipo, m.nome, m.email, m.assunto, m.campos, m.pagina, m.criada_em,
              m.aviso_tentativas, m.aviso_chave
  )
  select coalesce(jsonb_agg(to_jsonb(upd) order by upd.id), '[]'::jsonb) into v_rows from upd;

  return jsonb_build_object('ok', true, 'ligado', true, 'to', v_cfg.notify_to, 'from', v_cfg.notify_from,
                            'items', v_rows);
end $function$;

create or replace function public.svc_form_notice_result(p_id bigint, p_ok boolean, p_email_id text, p_error text, p_certo boolean default true)
returns jsonb language plpgsql security definer set search_path = forms, pg_temp as $function$
begin
  if p_ok then
    update forms.mensagens
       set aviso = 'enviado', aviso_id = left(p_email_id, 100), aviso_em = now(), aviso_erro = null
     where id = p_id and aviso = 'enviando';
  else
    update forms.mensagens
       set aviso = case when aviso_tentativas >= 10 then 'desistiu' else 'falhou' end,
           aviso_erro = left(coalesce(p_error, 'erro'), 500),
           aviso_chave = case when p_certo then null else aviso_chave end
     where id = p_id and aviso = 'enviando';
  end if;
  return jsonb_build_object('ok', found);
end $function$;

create or replace function public.svc_form_health() returns jsonb
language sql security definer set search_path = forms, pg_temp as $function$
  select jsonb_build_object(
    'ligado', (select avisos_ligados from forms.settings where id),
    'mensagens', (select count(*) from forms.mensagens),
    'ultimas24h', (select count(*) from forms.mensagens where criada_em > now() - interval '1 day'),
    'avisosPendentes', (select count(*) from forms.mensagens where aviso in ('pendente', 'enviando', 'falhou') and status <> 'spam'),
    'avisosDesistidos', (select count(*) from forms.mensagens where aviso = 'desistiu'),
    'ultimaMensagem', (select max(criada_em) from forms.mensagens),
    'ultimoAviso', (select max(aviso_em) from forms.mensagens)
  )
$function$;

do $$ declare f text; begin
  foreach f in array array['public.svc_form_submit(text,text,text,text,jsonb,text,text,text)', 'public.svc_form_notices_claim(bigint,integer)', 'public.svc_form_notice_result(bigint,boolean,text,text,boolean)', 'public.svc_form_health()'] loop
    execute format('revoke all on function %s from public, anon, authenticated', f);
    execute format('grant execute on function %s to service_role', f);
  end loop;
end $$;
revoke all on function forms.marcar(bigint, text), forms.reenviar_avisos() from public;
