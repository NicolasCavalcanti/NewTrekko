-- =============================================================================
-- Trekko — pagamento por PIX com o Mercado Pago (migração 004)
-- =============================================================================
-- O que esta migração faz
--   * Cria o esquema privado "billing" (fica fora da API pública do Supabase):
--     cobranças PIX (orders do Mercado Pago), repasses aos guias, contestações,
--     notificações recebidas do Mercado Pago, feriados nacionais e configurações.
--   * Acrescenta colunas em enrollments, expeditions e guide_pix_keys.
--   * Travas no banco:
--       - inscrição em expedição paga só pelo servidor, depois de gerar o PIX
--         (antes o site confirmava a vaga sem pagamento);
--       - reserva com pagamento não pode ser apagada; expedição com reserva
--         paga não pode ser apagada, cancelada sem reembolso nem mudar de data;
--       - vagas disponíveis mantidas pelo banco (o app mandava "vagas = capacidade"
--         ao editar, apagando as reservas da conta);
--       - o guia não marca a própria chave PIX como aprovada.
--   * Funções chamadas pelo site (usuário logado, prefixo pay_), pela função
--     "pagamentos" do servidor (service_role, prefixo svc_) e funções de
--     administração para o SQL Editor (billing.aprovar_chave_pix etc.).
-- Regras de negócio (decididas em 09/12/2026)
--   * Só PIX, recebido na conta Mercado Pago do Trekko (API Orders).
--   * Reembolso integral se o viajante cancelar até 7 dias antes da data da
--     expedição; depois disso, sem reembolso, salvo cancelamento pelo guia ou
--     expedição não realizada (contestação aceita).
--   * Repasse ao guia por PIX depois de 2 dias úteis do fim da expedição
--     (prazo de contestação), descontados 4% do Trekko e a tarifa do PIX do
--     Mercado Pago (0,99%, ajustável). O repasse é liberado pelo sistema e
--     enviado pelo Trekko no app do Mercado Pago (billing.repasses_a_pagar →
--     billing.marcar_repasse_pago).
-- Pode ser executada mais de uma vez.
-- =============================================================================
begin;

create extension if not exists pgcrypto;

create schema if not exists billing;
revoke all on schema billing from public;

-- ─── Configurações ──────────────────────────────────────────────────────────
create table if not exists billing.settings (
  id boolean primary key default true check (id),
  payments_enabled boolean not null default false,      -- novas cobranças pelo site
  payouts_enabled boolean not null default true,        -- libera repasses para o Trekko pagar
  mp_env text not null default 'test' check (mp_env in ('test', 'production')),
  platform_fee_percent numeric(5,2) not null default 4.00,
  gateway_fee_percent numeric(5,2) not null default 0.99, -- tarifa do PIX no Mercado Pago, descontada do repasse
  test_autopay boolean not null default true,            -- ambiente de testes: o Mercado Pago aprova o PIX sozinho
  hold_minutes integer not null default 30,              -- vaga segurada enquanto o PIX não é pago
  refund_full_days integer not null default 7,           -- reembolso integral até N dias antes
  withdrawal_enabled boolean not null default false,     -- arrependimento (CDC art. 49): integral até N dias após o pagamento...
  withdrawal_days integer not null default 7,
  withdrawal_min_hours integer not null default 48,      -- ...se faltarem pelo menos estas horas para o dia da expedição
  payout_business_days integer not null default 2,       -- repasse depois de N dias úteis do fim
  min_charge numeric(10,2) not null default 5.00,
  max_spots_per_checkout integer not null default 10,
  max_pending_per_user integer not null default 3,
  terms_version text not null default '2026-12-09',
  updated_at timestamptz not null default now()
);
insert into billing.settings (id) values (true) on conflict (id) do nothing;
alter table billing.settings add column if not exists withdrawal_enabled boolean not null default false;
alter table billing.settings add column if not exists withdrawal_days integer not null default 7;
alter table billing.settings add column if not exists withdrawal_min_hours integer not null default 48;
alter table billing.settings add column if not exists gateway_fee_percent numeric(5,2) not null default 0.99;
alter table billing.settings add column if not exists test_autopay boolean not null default true;

create table if not exists billing.holidays (
  day date primary key,
  name text not null
);
insert into billing.holidays (day, name) values
  ('2026-01-01', 'Confraternização Universal'),
  ('2026-02-16', 'Carnaval (segunda)'),
  ('2026-02-17', 'Carnaval (terça)'),
  ('2026-04-03', 'Sexta-feira Santa'),
  ('2026-04-21', 'Tiradentes'),
  ('2026-05-01', 'Dia do Trabalho'),
  ('2026-06-04', 'Corpus Christi'),
  ('2026-09-07', 'Independência'),
  ('2026-10-12', 'Nossa Senhora Aparecida'),
  ('2026-11-02', 'Finados'),
  ('2026-11-15', 'Proclamação da República'),
  ('2026-11-20', 'Dia Nacional de Zumbi e da Consciência Negra'),
  ('2026-12-25', 'Natal'),
  ('2027-01-01', 'Confraternização Universal'),
  ('2027-02-08', 'Carnaval (segunda)'),
  ('2027-02-09', 'Carnaval (terça)'),
  ('2027-03-26', 'Sexta-feira Santa'),
  ('2027-04-21', 'Tiradentes'),
  ('2027-05-01', 'Dia do Trabalho'),
  ('2027-05-27', 'Corpus Christi'),
  ('2027-09-07', 'Independência'),
  ('2027-10-12', 'Nossa Senhora Aparecida'),
  ('2027-11-02', 'Finados'),
  ('2027-11-15', 'Proclamação da República'),
  ('2027-11-20', 'Dia Nacional de Zumbi e da Consciência Negra'),
  ('2027-12-25', 'Natal'),
  ('2028-01-01', 'Confraternização Universal'),
  ('2028-02-28', 'Carnaval (segunda)'),
  ('2028-02-29', 'Carnaval (terça)'),
  ('2028-04-14', 'Sexta-feira Santa'),
  ('2028-04-21', 'Tiradentes'),
  ('2028-05-01', 'Dia do Trabalho'),
  ('2028-06-15', 'Corpus Christi'),
  ('2028-09-07', 'Independência'),
  ('2028-10-12', 'Nossa Senhora Aparecida'),
  ('2028-11-02', 'Finados'),
  ('2028-11-15', 'Proclamação da República'),
  ('2028-11-20', 'Dia Nacional de Zumbi e da Consciência Negra'),
  ('2028-12-25', 'Natal'),
  ('2029-01-01', 'Confraternização Universal'),
  ('2029-02-12', 'Carnaval (segunda)'),
  ('2029-02-13', 'Carnaval (terça)'),
  ('2029-03-30', 'Sexta-feira Santa'),
  ('2029-04-21', 'Tiradentes'),
  ('2029-05-01', 'Dia do Trabalho'),
  ('2029-05-31', 'Corpus Christi'),
  ('2029-09-07', 'Independência'),
  ('2029-10-12', 'Nossa Senhora Aparecida'),
  ('2029-11-02', 'Finados'),
  ('2029-11-15', 'Proclamação da República'),
  ('2029-11-20', 'Dia Nacional de Zumbi e da Consciência Negra'),
  ('2029-12-25', 'Natal'),
  ('2030-01-01', 'Confraternização Universal'),
  ('2030-03-04', 'Carnaval (segunda)'),
  ('2030-03-05', 'Carnaval (terça)'),
  ('2030-04-19', 'Sexta-feira Santa'),
  ('2030-04-21', 'Tiradentes'),
  ('2030-05-01', 'Dia do Trabalho'),
  ('2030-06-20', 'Corpus Christi'),
  ('2030-09-07', 'Independência'),
  ('2030-10-12', 'Nossa Senhora Aparecida'),
  ('2030-11-02', 'Finados'),
  ('2030-11-15', 'Proclamação da República'),
  ('2030-11-20', 'Dia Nacional de Zumbi e da Consciência Negra'),
  ('2030-12-25', 'Natal'),
  ('2031-01-01', 'Confraternização Universal'),
  ('2031-02-24', 'Carnaval (segunda)'),
  ('2031-02-25', 'Carnaval (terça)'),
  ('2031-04-11', 'Sexta-feira Santa'),
  ('2031-04-21', 'Tiradentes'),
  ('2031-05-01', 'Dia do Trabalho'),
  ('2031-06-12', 'Corpus Christi'),
  ('2031-09-07', 'Independência'),
  ('2031-10-12', 'Nossa Senhora Aparecida'),
  ('2031-11-02', 'Finados'),
  ('2031-11-15', 'Proclamação da República'),
  ('2031-11-20', 'Dia Nacional de Zumbi e da Consciência Negra'),
  ('2031-12-25', 'Natal')
on conflict (day) do nothing;

-- ─── Tabelas novas ──────────────────────────────────────────────────────────
create table if not exists billing.payouts (
  id bigserial primary key,
  expedition_id bigint not null references public.expeditions(id) on delete restrict,
  guide_id text not null,
  gross numeric(10,2) not null default 0,
  gateway_fees numeric(10,2) not null default 0,
  platform_fee numeric(10,2) not null default 0,
  net numeric(10,2) not null default 0,
  status text not null default 'scheduled'
    check (status in ('scheduled', 'blocked', 'processing', 'completed', 'failed', 'cancelled')),
  status_detail text,
  scheduled_for timestamptz not null,
  pix_key_type text,
  pix_key text,
  document_number text,
  holder_name text,
  mp_env text,
  transfer_ref text,                                     -- identificador do PIX enviado (E2E) ou nota do Trekko
  external_reference text unique,
  transfer_fee numeric(10,2),
  requested_at timestamptz,
  completed_at timestamptz,
  failed_at timestamptz,
  attempts integer not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index if not exists payouts_one_open_per_expedition
  on billing.payouts (expedition_id) where status in ('scheduled', 'blocked');
create index if not exists payouts_guide_idx on billing.payouts (guide_id);

create table if not exists billing.charges (
  id bigserial primary key,
  enrollment_id bigint not null references public.enrollments(id) on delete restrict,
  expedition_id bigint not null references public.expeditions(id) on delete restrict,
  user_id uuid not null,
  guide_id text not null,
  spots integer not null check (spots > 0),
  unit_price numeric(10,2) not null,
  amount numeric(10,2) not null check (amount > 0),
  mp_env text not null,
  mp_order_id text unique,                               -- id da order no Mercado Pago (ORD...)
  mp_payment_id text,                                    -- id da transação PIX dentro da order (PAY...)
  ticket_url text,
  pix_payload text,
  pix_image text,
  pix_expires_at timestamptz,
  status text not null default 'creating'
    check (status in ('creating', 'pending', 'paid', 'expiring', 'expired', 'cancelling', 'cancelled', 'failed')),
  status_detail text,
  paid_at timestamptz,
  gateway_fee numeric(10,2),                             -- tarifa do PIX (percentual vigente no pagamento)
  net_value numeric(10,2),
  last_polled_at timestamptz,
  last_delete_at timestamptz,
  refund_status text check (refund_status in ('requested', 'sending', 'processing', 'done', 'failed')),
  refund_value numeric(10,2),
  refund_reason text,
  refund_requested_at timestamptz,
  refund_sent_at timestamptz,
  refund_attempts integer not null default 0,
  refunded_at timestamptz,
  refund_error text,
  payout_id bigint references billing.payouts(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists charges_enrollment_idx on billing.charges (enrollment_id);
create index if not exists charges_expedition_idx on billing.charges (expedition_id);
create index if not exists charges_user_idx on billing.charges (user_id);
create index if not exists charges_payout_idx on billing.charges (payout_id);

create table if not exists billing.disputes (
  id bigserial primary key,
  charge_id bigint not null references billing.charges(id),
  enrollment_id bigint not null,
  expedition_id bigint not null,
  user_id uuid not null,
  reason text not null check (reason in ('guide_no_show', 'expedition_not_completed')),
  description text,
  status text not null default 'open' check (status in ('open', 'refunded', 'rejected')),
  resolution_note text,
  created_at timestamptz not null default now(),
  resolved_at timestamptz
);
create unique index if not exists disputes_one_open_per_charge on billing.disputes (charge_id) where status = 'open';

create table if not exists billing.webhook_events (
  id text primary key,
  event text not null,
  object_id text,
  payload jsonb not null,
  received_at timestamptz not null default now(),
  result text
);

create table if not exists billing.audit_log (
  id bigserial primary key,
  at timestamptz not null default now(),
  actor text not null,
  action text not null,
  entity text,
  entity_id text,
  data jsonb
);

create table if not exists billing.routine_runs (
  id bigserial primary key,
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  summary jsonb
);

-- Nada do esquema billing é acessível pela API; RLS ligado e sem políticas, por garantia.
do $$ declare t text; begin
  foreach t in array array['settings','holidays','payouts','charges','disputes','webhook_events',
                           'audit_log','routine_runs'] loop
    execute format('alter table billing.%I enable row level security', t);
    execute format('revoke all on billing.%I from public', t);
  end loop;
  if exists (select 1 from pg_roles where rolname = 'anon') then
    execute 'revoke all on all tables in schema billing from anon, authenticated, service_role';
    execute 'revoke all on all sequences in schema billing from anon, authenticated, service_role';
    execute 'revoke all on schema billing from anon, authenticated, service_role';
  end if;
end $$;

-- ─── Colunas novas nas tabelas do app ───────────────────────────────────────
alter table public.enrollments add column if not exists unit_price numeric(10,2);
alter table public.enrollments add column if not exists amount numeric(10,2);
alter table public.enrollments add column if not exists hold_expires_at timestamptz;
alter table public.enrollments add column if not exists cancelled_at timestamptz;
alter table public.enrollments add column if not exists cancelled_by text;
alter table public.enrollments add column if not exists cancel_reason text;
alter table public.enrollments add column if not exists updated_at timestamptz default now();
do $$ begin
  alter table public.enrollments add constraint enrollments_cancelled_by_check
    check (cancelled_by is null or cancelled_by in ('traveler', 'guide', 'system', 'admin'));
exception when duplicate_object then null; end $$;
-- uma inscrição ativa por pessoa e expedição (as canceladas ficam no histórico)
alter table public.enrollments drop constraint if exists enrollments_expedition_id_user_id_key;
create unique index if not exists enrollments_active_unique
  on public.enrollments (expedition_id, user_id) where status <> 'cancelled';
create index if not exists enrollments_user_idx on public.enrollments (user_id);

alter table public.expeditions add column if not exists cancelled_at timestamptz;
alter table public.expeditions add column if not exists cancel_reason text;
alter table public.expeditions add column if not exists updated_at timestamptz default now();

alter table public.guide_pix_keys add column if not exists holder_name text;
alter table public.guide_pix_keys add column if not exists document_type text;
alter table public.guide_pix_keys add column if not exists document_number text;
alter table public.guide_pix_keys add column if not exists accepted_terms_at timestamptz;
alter table public.guide_pix_keys add column if not exists terms_version text;
alter table public.guide_pix_keys add column if not exists reviewed_at timestamptz;
alter table public.guide_pix_keys add column if not exists review_note text;
alter table public.guide_pix_keys add column if not exists ownership_confirmed_at timestamptz;
do $$ begin
  alter table public.guide_pix_keys add constraint guide_pix_keys_document_type_check
    check (document_type is null or document_type in ('cpf', 'cnpj'));
exception when duplicate_object then null; end $$;

-- ─── Funções auxiliares ─────────────────────────────────────────────────────
create or replace function billing.cfg() returns billing.settings
language sql stable security definer set search_path = billing, pg_temp as $$
  select * from billing.settings where id
$$;

-- Papel da requisição: 'anon'/'authenticated' (site), 'service_role' (servidor) ou 'sql' (SQL Editor, pg_cron)
create or replace function billing.jwt_role() returns text language sql stable as $$
  select coalesce(nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role',
                  nullif(current_setting('request.jwt.claim.role', true), ''),
                  'sql')
$$;
create or replace function billing.is_privileged() returns boolean language sql stable as $$
  select billing.jwt_role() not in ('anon', 'authenticated')
$$;

create or replace function billing.today_brt() returns date language sql stable as $$
  select (now() at time zone 'America/Sao_Paulo')::date
$$;

-- Data da expedição como o guia escolheu (o app grava 00:00 UTC ou 12:00 de Brasília)
create or replace function billing.trip_date(p_start timestamptz) returns date language sql immutable as $$
  select (p_start at time zone 'UTC')::date
$$;
create or replace function billing.trip_end_date(p_start timestamptz, p_end timestamptz) returns date language sql immutable as $$
  select greatest((p_start at time zone 'UTC')::date, coalesce((p_end at time zone 'UTC')::date, (p_start at time zone 'UTC')::date))
$$;

create or replace function billing.is_business_day(d date) returns boolean
language sql stable security definer set search_path = billing, pg_temp as $$
  select extract(isodow from d) < 6 and not exists (select 1 from billing.holidays h where h.day = d)
$$;

create or replace function billing.add_business_days(d date, n integer) returns date
language plpgsql stable as $$
declare r date := d; c integer := 0;
begin
  while c < n loop
    r := r + 1;
    if billing.is_business_day(r) then c := c + 1; end if;
  end loop;
  return r;
end $$;

-- Fim do prazo de contestação = 0h (Brasília) do dia seguinte ao N-ésimo dia útil após o fim da expedição.
-- O repasse sai na primeira rotina depois desse horário.
create or replace function billing.contest_deadline(p_start timestamptz, p_end timestamptz) returns timestamptz
language sql stable as $$
  select ((billing.add_business_days(billing.trip_end_date(p_start, p_end), (billing.cfg()).payout_business_days) + 1)::timestamp
          at time zone 'America/Sao_Paulo')
$$;

create or replace function billing.price_value(p text) returns numeric language plpgsql immutable as $$
declare t text;
begin
  if p is null then return null; end if;
  t := regexp_replace(p, '[^0-9,.]', '', 'g');
  if t = '' then return null; end if;
  if position(',' in t) > 0 then t := replace(replace(t, '.', ''), ',', '.'); end if;
  return round(t::numeric, 2);
exception when others then return null;
end $$;

create or replace function billing.brl(v numeric) returns text language sql immutable as $$
  select 'R$ ' || translate(to_char(coalesce(v, 0), 'FM999,999,990.00'), ',.', '.,')
$$;

create or replace function billing.cpf_valido(d text) returns boolean language plpgsql immutable as $$
declare s integer; r integer; i integer;
begin
  if d is null or d !~ '^\d{11}$' or d ~ '^(\d)\1{10}$' then return false; end if;
  s := 0; for i in 1..9 loop s := s + substr(d, i, 1)::integer * (11 - i); end loop;
  r := (s * 10) % 11; if r = 10 then r := 0; end if;
  if r <> substr(d, 10, 1)::integer then return false; end if;
  s := 0; for i in 1..10 loop s := s + substr(d, i, 1)::integer * (12 - i); end loop;
  r := (s * 10) % 11; if r = 10 then r := 0; end if;
  return r = substr(d, 11, 1)::integer;
end $$;

-- CNPJ numérico ou alfanumérico (Receita Federal, a partir de jul/2026): valor do caractere = código ASCII − 48
create or replace function billing.cnpj_valido(d text) returns boolean language plpgsql immutable as $$
declare w1 integer[] := array[5,4,3,2,9,8,7,6,5,4,3,2];
        w2 integer[] := array[6,5,4,3,2,9,8,7,6,5,4,3,2];
        s integer; r integer; i integer;
begin
  if d is null or d !~ '^[0-9A-Z]{12}[0-9]{2}$' or d ~ '^(.)\1{13}$' then return false; end if;
  s := 0; for i in 1..12 loop s := s + (ascii(substr(d, i, 1)) - 48) * w1[i]; end loop;
  r := s % 11; r := case when r < 2 then 0 else 11 - r end;
  if r <> substr(d, 13, 1)::integer then return false; end if;
  s := 0; for i in 1..13 loop s := s + (ascii(substr(d, i, 1)) - 48) * w2[i]; end loop;
  r := s % 11; r := case when r < 2 then 0 else 11 - r end;
  return r = substr(d, 14, 1)::integer;
end $$;

create or replace function billing.normalize_doc(p_type text, p_doc text) returns text language sql immutable as $$
  select case p_type
           when 'cpf' then case when billing.cpf_valido(regexp_replace(coalesce(p_doc, ''), '\D', '', 'g'))
                                then regexp_replace(p_doc, '\D', '', 'g') end
           when 'cnpj' then case when billing.cnpj_valido(upper(regexp_replace(coalesce(p_doc, ''), '[^0-9A-Za-z]', '', 'g')))
                                 then upper(regexp_replace(p_doc, '[^0-9A-Za-z]', '', 'g')) end
         end
$$;

-- Chave PIX no formato guardado; null se inválida
create or replace function billing.normalize_pix_key(p_type text, p_key text) returns text language plpgsql immutable as $$
declare k text := btrim(coalesce(p_key, ''));
begin
  if p_type in ('cpf', 'cnpj') then
    return billing.normalize_doc(p_type, k);
  elsif p_type = 'email' then
    k := lower(k);
    if k !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' or length(k) > 77 then return null; end if;
    return k;
  elsif p_type = 'phone' then
    k := regexp_replace(k, '\D', '', 'g');
    if length(k) = 13 and left(k, 2) = '55' then k := substr(k, 3); end if;
    if k !~ '^[1-9][0-9]9[0-9]{8}$' then return null; end if;
    return k;
  elsif p_type = 'random' then
    k := lower(k);
    if k !~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then return null; end if;
    return k;
  end if;
  return null;
end $$;

create or replace function billing.audit(p_actor text, p_action text, p_entity text, p_entity_id text, p_data jsonb default null)
returns void language sql security definer set search_path = billing, pg_temp as $$
  insert into billing.audit_log (actor, action, entity, entity_id, data) values (p_actor, p_action, p_entity, p_entity_id, p_data)
$$;

create or replace function billing.err(p_code text, p_message text) returns jsonb language sql immutable as $$
  select jsonb_build_object('ok', false, 'code', p_code, 'error', p_message)
$$;

-- Quanto volta se o viajante cancelar agora (regra única usada na prévia e no cancelamento)
create or replace function billing.refund_on_cancel(p_amount numeric, p_paid_at timestamptz, p_trip date) returns numeric
language plpgsql stable as $$
declare v_cfg billing.settings := billing.cfg(); v_today date := billing.today_brt();
begin
  if p_trip <= v_today then return 0; end if;
  if p_trip - v_today >= v_cfg.refund_full_days then return p_amount; end if;
  if v_cfg.withdrawal_enabled and p_paid_at > now() - make_interval(days => v_cfg.withdrawal_days)
     and (p_trip::timestamp at time zone 'America/Sao_Paulo') - now() >= make_interval(hours => v_cfg.withdrawal_min_hours) then
    return p_amount;
  end if;
  return 0;
end $$;

-- Cobrança que entra no repasse: paga, sem reembolso e sem contestação aberta
create or replace function billing.charge_payable(c billing.charges) returns boolean
language sql stable security definer set search_path = billing, pg_temp as $$
  select c.status = 'paid' and c.refund_status is null
     and not exists (select 1 from billing.disputes d where d.charge_id = c.id and d.status = 'open')
$$;

-- Expedição com dinheiro envolvido (PIX gerado ou pago e ainda não devolvido)
create or replace function billing.expedition_has_money(p_expedition_id bigint) returns boolean
language sql stable security definer set search_path = billing, pg_temp as $$
  select exists (select 1 from billing.charges c
                  where c.expedition_id = p_expedition_id
                    and c.status in ('creating', 'pending', 'paid', 'expiring', 'cancelling')
                    and c.refund_status is distinct from 'done')
$$;

-- Tarifa do PIX de uma cobrança: a gravada quando foi paga ou, se faltar, o percentual vigente
create or replace function billing.charge_fee(p_amount numeric, p_fee numeric) returns numeric
language sql stable as $$
  select coalesce(p_fee, round(coalesce(p_amount, 0) * (billing.cfg()).gateway_fee_percent / 100, 2))
$$;

-- Recalcula o repasse em aberto de uma expedição (valores e cobranças incluídas)
create or replace function billing.recalc_payout(p_expedition_id bigint) returns bigint
language plpgsql security definer set search_path = billing, public, pg_temp as $$
declare
  v_cfg billing.settings := billing.cfg();
  v_exp public.expeditions;
  v_open billing.payouts;
  v_cnt integer; v_gross numeric; v_fees numeric; v_fee numeric;
begin
  select * into v_exp from public.expeditions where id = p_expedition_id;
  if not found then return null; end if;
  select * into v_open from billing.payouts
   where expedition_id = p_expedition_id and status in ('scheduled', 'blocked') for update;
  if found then
    update billing.charges c set payout_id = null, updated_at = now()
     where c.payout_id = v_open.id and not billing.charge_payable(c);
  end if;
  select count(*), coalesce(sum(c.amount), 0), coalesce(sum(billing.charge_fee(c.amount, c.gateway_fee)), 0)
    into v_cnt, v_gross, v_fees
    from billing.charges c
   where c.expedition_id = p_expedition_id and billing.charge_payable(c)
     and (c.payout_id is null or c.payout_id = v_open.id);
  if v_cnt = 0 then
    if v_open.id is not null then
      update billing.charges set payout_id = null where payout_id = v_open.id;
      update billing.payouts set gross = 0, gateway_fees = 0, platform_fee = 0, net = 0, status = 'cancelled',
             status_detail = 'sem valores a repassar', updated_at = now()
       where id = v_open.id;
    end if;
    return null;
  end if;
  if v_open.id is null then
    insert into billing.payouts (expedition_id, guide_id, scheduled_for, status)
    values (p_expedition_id, v_exp.guide_id, billing.contest_deadline(v_exp.start_date, v_exp.end_date), 'scheduled')
    returning * into v_open;
  end if;
  update billing.charges c set payout_id = v_open.id, updated_at = now()
   where c.expedition_id = p_expedition_id and billing.charge_payable(c) and c.payout_id is null;
  v_fee := round(v_gross * v_cfg.platform_fee_percent / 100, 2);
  update billing.payouts
     set gross = v_gross, gateway_fees = v_fees, platform_fee = v_fee, net = v_gross - v_fees - v_fee,
         scheduled_for = billing.contest_deadline(v_exp.start_date, v_exp.end_date), updated_at = now()
   where id = v_open.id;
  return v_open.id;
end $$;

-- ─── Travas nas tabelas do app ──────────────────────────────────────────────
-- Inscrição direta (site): só em expedição gratuita, sempre "confirmed"
create or replace function public.enrollments_guard_insert() returns trigger
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare v_price text;
begin
  if billing.is_privileged() then
    new.updated_at := now();
    return new;
  end if;
  select price into v_price from public.expeditions where id = new.expedition_id;
  if coalesce(billing.price_value(v_price), 0) > 0 then
    raise exception 'Esta expedição é paga: a vaga é reservada pelo pagamento PIX no site.';
  end if;
  new.status := 'confirmed';
  new.unit_price := null; new.amount := null; new.hold_expires_at := null;
  new.cancelled_at := null; new.cancelled_by := null; new.cancel_reason := null;
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists enrollments_guard_insert on public.enrollments;
create trigger enrollments_guard_insert before insert on public.enrollments
  for each row execute function public.enrollments_guard_insert();

-- Mudança de status: devolve a vaga ao cancelar e a reserva de novo ao reativar
create or replace function public.enrollments_status_change() returns trigger
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare v_spots integer;
begin
  if not billing.is_privileged() then
    raise exception 'Alteração de inscrição não permitida';
  end if;
  if new.expedition_id <> old.expedition_id or new.user_id <> old.user_id or new.spots <> old.spots then
    raise exception 'A inscrição não pode mudar de expedição, de pessoa ou de número de vagas';
  end if;
  if old.status <> 'cancelled' and new.status = 'cancelled' then
    update public.expeditions set available_spots = least(capacity, available_spots + old.spots)
     where id = old.expedition_id;
    new.cancelled_at := coalesce(new.cancelled_at, now());
    new.hold_expires_at := null;
  elsif old.status = 'cancelled' and new.status <> 'cancelled' then
    select available_spots into v_spots from public.expeditions
     where id = new.expedition_id and status <> 'cancelled' for update;
    if not found then raise exception 'Expedição não encontrada ou cancelada'; end if;
    if v_spots < new.spots then raise exception 'Vagas insuficientes'; end if;
    update public.expeditions set available_spots = available_spots - new.spots where id = new.expedition_id;
    new.cancelled_at := null; new.cancelled_by := null; new.cancel_reason := null;
  end if;
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists enrollments_status_change on public.enrollments;
create trigger enrollments_status_change before update on public.enrollments
  for each row execute function public.enrollments_status_change();

create or replace function public.enrollments_guard_delete() returns trigger
language plpgsql security definer set search_path = public, billing, pg_temp as $$
begin
  if exists (select 1 from billing.charges c where c.enrollment_id = old.id) then
    raise exception 'Reserva com pagamento não pode ser apagada; cancele em Minhas Reservas.';
  end if;
  return old;
end $$;

drop trigger if exists enrollments_guard_delete on public.enrollments;
create trigger enrollments_guard_delete before delete on public.enrollments
  for each row execute function public.enrollments_guard_delete();

-- Expedição: vagas mantidas pelo banco; com reserva paga, não muda de data nem é cancelada por fora
create or replace function public.expeditions_guard_update() returns trigger
language plpgsql security definer set search_path = public, billing, pg_temp as $$
begin
  -- atualização interna das vagas (feita pelos gatilhos de inscrição)
  if pg_trigger_depth() > 1 then
    return new;
  end if;
  if new.guide_id is distinct from old.guide_id and not billing.is_privileged() then
    raise exception 'O guia da expedição não pode ser trocado';
  end if;
  new.available_spots := old.available_spots + (new.capacity - old.capacity);
  if new.available_spots < 0 then
    raise exception 'A capacidade não pode ser menor que as vagas já reservadas (%).', old.capacity - old.available_spots;
  end if;
  if new.available_spots > new.capacity then new.available_spots := new.capacity; end if;
  if billing.expedition_has_money(old.id) then
    if new.start_date is distinct from old.start_date or new.end_date is distinct from old.end_date then
      raise exception 'Esta expedição já tem reservas com pagamento: a data não pode mudar. Para remarcar, use "Remover" (os viajantes recebem reembolso integral) e crie outra expedição.';
    end if;
    if new.status = 'cancelled' and old.status <> 'cancelled' and not billing.is_privileged() then
      raise exception 'Esta expedição tem reservas com pagamento. Use "Remover" no painel para cancelar com reembolso integral aos viajantes.';
    end if;
  end if;
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists expeditions_guard_update on public.expeditions;
create trigger expeditions_guard_update before update on public.expeditions
  for each row execute function public.expeditions_guard_update();

create or replace function public.expeditions_guard_delete() returns trigger
language plpgsql security definer set search_path = public, billing, pg_temp as $$
begin
  if exists (select 1 from billing.charges c where c.expedition_id = old.id) then
    raise exception 'Esta expedição tem reservas com pagamento e não pode ser apagada. Use "Remover" no painel: as reservas são canceladas com reembolso integral.';
  end if;
  return old;
end $$;

drop trigger if exists expeditions_guard_delete on public.expeditions;
create trigger expeditions_guard_delete before delete on public.expeditions
  for each row execute function public.expeditions_guard_delete();

-- Chave PIX: o próprio guia só grava como "pendente" (a aprovação é do Trekko)
create or replace function public.guide_pix_keys_guard() returns trigger
language plpgsql security definer set search_path = public, billing, pg_temp as $$
begin
  if tg_op = 'UPDATE' and new.user_id <> old.user_id then
    raise exception 'Chave PIX não pode mudar de dono';
  end if;
  if not billing.is_privileged() then
    new.pix_key_status := 'pending';
    new.pix_key_verified := false;
    new.reviewed_at := null;
    new.review_note := null;
    new.ownership_confirmed_at := null;
  end if;
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists guide_pix_keys_guard on public.guide_pix_keys;
create trigger guide_pix_keys_guard before insert or update on public.guide_pix_keys
  for each row execute function public.guide_pix_keys_guard();

-- RPCs antigas do app: pagas não passam por aqui
create or replace function public.enroll_in_expedition(
  p_expedition_id bigint, p_user_id text, p_user_name text, p_user_email text, p_spots integer
) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare v_price text;
begin
  if auth.uid() is null or p_user_id is distinct from auth.uid()::text then
    return jsonb_build_object('success', false, 'error', 'Faça login para se inscrever');
  end if;
  if p_spots is null or p_spots < 1 or p_spots > 20 then
    return jsonb_build_object('success', false, 'error', 'Número de vagas inválido');
  end if;
  select price into v_price from expeditions where id = p_expedition_id;
  if coalesce(billing.price_value(v_price), 0) > 0 then
    return jsonb_build_object('success', false, 'error', 'Esta expedição é paga: reserve pelo botão "Pagar e Reservar".');
  end if;
  if exists (select 1 from enrollments where expedition_id = p_expedition_id and user_id = p_user_id and status <> 'cancelled') then
    return jsonb_build_object('success', false, 'error', 'Você já está inscrito nesta expedição');
  end if;
  insert into enrollments (expedition_id, user_id, user_name, user_email, spots, status)
  values (p_expedition_id, p_user_id, p_user_name, p_user_email, p_spots, 'confirmed');
  return jsonb_build_object('success', true, 'error', null);
exception when others then
  return jsonb_build_object('success', false, 'error', sqlerrm);
end $$;

create or replace function public.cancel_enrollment(p_expedition_id bigint, p_user_id text)
returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
begin
  if auth.uid() is null or p_user_id is distinct from auth.uid()::text then
    return jsonb_build_object('success', false, 'error', 'Faça login para cancelar');
  end if;
  if exists (select 1 from enrollments e join billing.charges c on c.enrollment_id = e.id
              where e.expedition_id = p_expedition_id and e.user_id = p_user_id and e.status <> 'cancelled') then
    return jsonb_build_object('success', false, 'error', 'Reserva com pagamento: cancele em Minhas Reservas.');
  end if;
  delete from enrollments where expedition_id = p_expedition_id and user_id = p_user_id and status <> 'cancelled';
  if not found then
    return jsonb_build_object('success', false, 'error', 'Inscrição não encontrada');
  end if;
  return jsonb_build_object('success', true, 'error', null);
exception when others then
  return jsonb_build_object('success', false, 'error', sqlerrm);
end $$;

-- ─── Funções do site (usuário logado) ───────────────────────────────────────
create or replace function public.pay_public_settings() returns jsonb
language sql stable security definer set search_path = billing, pg_temp as $$
  select jsonb_build_object('enabled', s.payments_enabled, 'env', s.mp_env,
                            'platformFeePercent', s.platform_fee_percent, 'gatewayFeePercent', s.gateway_fee_percent,
                            'refundFullDays', s.refund_full_days,
                            'holdMinutes', s.hold_minutes, 'payoutBusinessDays', s.payout_business_days,
                            'minCharge', s.min_charge, 'maxSpots', s.max_spots_per_checkout,
                            'withdrawal', jsonb_build_object('enabled', s.withdrawal_enabled, 'days', s.withdrawal_days, 'minHours', s.withdrawal_min_hours))
    from billing.settings s where s.id
$$;

-- Antes de abrir o PIX: valor, prazo de reembolso e se já há PIX pendente
create or replace function public.pay_checkout_info(p_expedition_id bigint) returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare
  v_uid uuid := auth.uid();
  v_cfg billing.settings := billing.cfg();
  e public.expeditions; v_price numeric; v_trip date; v_today date := billing.today_brt();
  v_enr public.enrollments; v_chg billing.charges;
begin
  if v_uid is null then return billing.err('login', 'Entre na sua conta para reservar.'); end if;
  select * into e from public.expeditions where id = p_expedition_id;
  if not found then return billing.err('not_found', 'Expedição não encontrada.'); end if;
  v_price := billing.price_value(e.price);
  v_trip := billing.trip_date(e.start_date);
  select * into v_enr from public.enrollments
   where expedition_id = e.id and user_id = v_uid::text and status <> 'cancelled';
  if found then
    select * into v_chg from billing.charges where enrollment_id = v_enr.id order by id desc limit 1;
  end if;
  return jsonb_build_object(
    'ok', true,
    'enabled', v_cfg.payments_enabled,
    'env', v_cfg.mp_env,
    'expeditionId', e.id,
    'title', coalesce(e.title, e.trail_name, 'Expedição'),
    'status', e.status,
    'unitPrice', v_price,
    'available', e.available_spots,
    'tripDate', v_trip,
    'daysUntilTrip', v_trip - v_today,
    'refundDeadline', v_trip - v_cfg.refund_full_days,
    'refundFullDays', v_cfg.refund_full_days,
    'withdrawal', jsonb_build_object('enabled', v_cfg.withdrawal_enabled, 'days', v_cfg.withdrawal_days, 'minHours', v_cfg.withdrawal_min_hours),
    'holdMinutes', v_cfg.hold_minutes,
    'minCharge', v_cfg.min_charge,
    'maxSpots', v_cfg.max_spots_per_checkout,
    'isGuide', e.guide_id = v_uid::text,
    'enrollment', case when v_enr.id is null then null else jsonb_build_object(
        'id', v_enr.id, 'status', v_enr.status, 'spots', v_enr.spots, 'amount', v_enr.amount,
        'holdExpiresAt', v_enr.hold_expires_at, 'chargeStatus', v_chg.status) end
  );
end $$;

-- Situação de cada reserva para a página Minhas Reservas
create or replace function billing.reservation_view(v_enr public.enrollments) returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare
  v_cfg billing.settings := billing.cfg();
  e public.expeditions; c billing.charges; d billing.disputes; p billing.payouts;
  v_today date := billing.today_brt(); v_trip date; v_end date; v_deadline timestamptz;
  v_status text; v_paid boolean; v_refund numeric := 0;
  v_can_cancel boolean := false; v_can_contest boolean := false; v_can_pay boolean := false;
begin
  select * into e from public.expeditions where id = v_enr.expedition_id;
  select * into c from billing.charges where enrollment_id = v_enr.id and status <> 'failed' order by id desc limit 1;
  if c.id is not null then
    select * into d from billing.disputes where charge_id = c.id order by id desc limit 1;
    if c.payout_id is not null then select * into p from billing.payouts where id = c.payout_id; end if;
  end if;
  v_trip := billing.trip_date(e.start_date);
  v_end := billing.trip_end_date(e.start_date, e.end_date);
  v_deadline := billing.contest_deadline(e.start_date, e.end_date);
  v_paid := c.status = 'paid';

  if v_enr.status = 'pending_payment' then
    v_status := 'pending_payment';
    v_can_pay := c.status = 'pending' and v_enr.hold_expires_at > now();
    v_can_cancel := true;
  elsif v_enr.status = 'confirmed' then
    if c.id is null then
      v_status := 'confirmed';
      v_can_cancel := v_trip >= v_today;
    elsif v_paid and c.refund_status is not null then
      v_status := case when c.refund_status = 'done' then 'refunded' else 'refund_pending' end;
    elsif v_paid and d.status = 'open' then
      v_status := 'in_dispute';
    elsif v_paid and v_end < v_today then
      v_status := 'completed';
    elsif v_paid then
      v_status := 'paid';
    else
      v_status := 'confirmed';
    end if;
    if v_paid and c.refund_status is null then
      v_can_cancel := v_trip > v_today and coalesce(d.status, '') <> 'open';
      v_refund := billing.refund_on_cancel(c.amount, c.paid_at, v_trip);
      v_can_contest := v_trip <= v_today and now() < v_deadline and coalesce(d.status, '') <> 'open'
                       and coalesce(p.status, '') not in ('processing', 'completed');
    end if;
  else
    if v_paid and c.refund_status = 'done' then v_status := 'refunded';
    elsif v_paid and c.refund_status is not null then v_status := 'refund_pending';
    elsif v_paid then v_status := 'cancelled_no_refund';
    elsif v_enr.cancelled_by = 'system' then v_status := 'expired';
    else v_status := 'cancelled';
    end if;
  end if;

  return jsonb_build_object(
    'id', v_enr.id,
    'expeditionId', e.id,
    'status', v_status,
    'quantity', v_enr.spots,
    'totalAmount', coalesce(c.amount, v_enr.amount, round(coalesce(billing.price_value(e.price), 0) * v_enr.spots, 2)),
    'createdAt', v_enr.created_at,
    'cancelledAt', v_enr.cancelled_at,
    'cancelledBy', v_enr.cancelled_by,
    'expedition', jsonb_build_object(
        'id', e.id, 'title', coalesce(e.title, e.trail_name), 'startDate', e.start_date, 'endDate', e.end_date,
        'meetingPoint', case when v_status in ('paid', 'confirmed', 'completed', 'in_dispute') then e.meeting_point end,
        'status', e.status),
    'trail', jsonb_build_object('id', e.trail_id, 'name', e.trail_name, 'city', null, 'uf', null, 'imageUrl', null),
    'guide', jsonb_build_object('name', e.guide_name),
    'payment', case when c.id is null then null else jsonb_build_object(
        'status', c.status, 'amount', c.amount, 'paidAt', c.paid_at,
        'holdExpiresAt', v_enr.hold_expires_at,
        'refundStatus', c.refund_status, 'refundValue', c.refund_value, 'refundedAt', c.refunded_at,
        'disputeStatus', d.status, 'disputeReason', d.reason,
        'payoutStatus', p.status) end,
    'canPay', v_can_pay,
    'canCancel', v_can_cancel,
    'refundIfCancel', v_refund,
    'refundDeadline', v_trip - v_cfg.refund_full_days,
    'canContest', v_can_contest,
    'contestUntil', case when v_paid then v_deadline end
  );
end $$;

create or replace function public.pay_my_reservations() returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare v_uid uuid := auth.uid(); v_out jsonb;
begin
  if v_uid is null then return '[]'::jsonb; end if;
  select coalesce(jsonb_agg(billing.reservation_view(en) order by en.created_at desc), '[]'::jsonb) into v_out
    from public.enrollments en
   where en.user_id = v_uid::text
     and (en.status <> 'cancelled'
          or exists (select 1 from billing.charges c where c.enrollment_id = en.id and c.status = 'paid')
          or en.cancelled_at > now() - interval '3 days');
  return v_out;
end $$;

create or replace function public.pay_reservation(p_enrollment_id bigint) returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare v_enr public.enrollments;
begin
  select * into v_enr from public.enrollments where id = p_enrollment_id and user_id = auth.uid()::text;
  if not found then return null; end if;
  return billing.reservation_view(v_enr);
end $$;

create or replace function public.pay_contest_open(p_enrollment_id bigint, p_reason text, p_description text)
returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare
  v_uid uuid := auth.uid(); v_enr public.enrollments; v_view jsonb; c billing.charges; v_id bigint;
begin
  if v_uid is null then return billing.err('login', 'Entre na sua conta.'); end if;
  if p_reason not in ('guide_no_show', 'expedition_not_completed') then
    return billing.err('reason', 'Escolha o motivo da contestação.');
  end if;
  if length(btrim(coalesce(p_description, ''))) < 10 then
    return billing.err('description', 'Conte o que aconteceu (pelo menos 10 caracteres).');
  end if;
  select * into v_enr from public.enrollments where id = p_enrollment_id and user_id = v_uid::text for update;
  if not found then return billing.err('not_found', 'Reserva não encontrada.'); end if;
  v_view := billing.reservation_view(v_enr);
  if not coalesce((v_view ->> 'canContest')::boolean, false) then
    return billing.err('window', 'Esta reserva não está no prazo de contestação.');
  end if;
  select * into c from billing.charges where enrollment_id = v_enr.id and status = 'paid' order by id desc limit 1 for update;
  insert into billing.disputes (charge_id, enrollment_id, expedition_id, user_id, reason, description)
  values (c.id, v_enr.id, v_enr.expedition_id, v_uid, p_reason, left(btrim(p_description), 2000))
  returning id into v_id;
  perform billing.recalc_payout(v_enr.expedition_id);
  perform billing.audit('traveler:' || v_uid, 'dispute_opened', 'dispute', v_id::text,
                        jsonb_build_object('enrollment', v_enr.id, 'reason', p_reason));
  return jsonb_build_object('ok', true, 'success', true, 'disputeId', v_id,
    'message', 'Contestação aberta. O repasse desta reserva fica suspenso até a análise do Trekko.');
end $$;

-- Prévia do cancelamento (o que acontece com o dinheiro)
create or replace function public.pay_cancel_quote(p_enrollment_id bigint) returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare v_enr public.enrollments; v jsonb; v_cfg billing.settings := billing.cfg();
begin
  select * into v_enr from public.enrollments where id = p_enrollment_id and user_id = auth.uid()::text;
  if not found then return billing.err('not_found', 'Reserva não encontrada.'); end if;
  v := billing.reservation_view(v_enr);
  return jsonb_build_object(
    'ok', true,
    'canCancel', v -> 'canCancel',
    'status', v -> 'status',
    'refund', v -> 'refundIfCancel',
    'amount', v -> 'totalAmount',
    'kind', case when v ->> 'status' = 'pending_payment' then 'pending'
                 when v ->> 'payment' is null then 'free'
                 when (v ->> 'refundIfCancel')::numeric > 0 then 'refund'
                 else 'no_refund' end,
    'refundFullDays', v_cfg.refund_full_days,
    'refundDeadline', v -> 'refundDeadline');
end $$;

-- Painel do guia
create or replace function billing.guide_net(p_amount numeric, p_fee numeric) returns numeric
language sql stable as $$
  select p_amount - billing.charge_fee(p_amount, p_fee) - round(p_amount * (billing.cfg()).platform_fee_percent / 100, 2)
$$;

create or replace function public.pay_guide_reservations() returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare v_uid uuid := auth.uid(); v_today date := billing.today_brt(); v_out jsonb;
begin
  if v_uid is null then return '[]'::jsonb; end if;
  select coalesce(jsonb_agg(x.j order by x.created_at desc), '[]'::jsonb) into v_out from (
    select en.created_at, jsonb_build_object(
      'id', en.id,
      'expeditionId', e.id,
      'expeditionTitle', coalesce(e.title, e.trail_name),
      'expeditionDate', e.start_date,
      'status', case
          when en.status = 'pending_payment' then 'pending'
          when c.id is null and en.status = 'confirmed' then 'free'
          when c.id is null then 'cancelled'
          when c.status <> 'paid' then 'cancelled'
          when c.refund_status is not null then 'refunded'
          when exists (select 1 from billing.disputes d where d.charge_id = c.id and d.status = 'open') then 'contested'
          when p.status = 'completed' then 'paid_out'
          when en.status = 'cancelled' then 'retained'
          when p.status = 'processing' or now() >= billing.contest_deadline(e.start_date, e.end_date) then 'released'
          when billing.trip_end_date(e.start_date, e.end_date) < v_today then 'completed'
          else 'paid' end,
      'userName', coalesce(nullif(split_part(btrim(en.user_name), ' ', 1), ''), 'Viajante'),
      'quantity', en.spots,
      'createdAt', en.created_at,
      'totalAmount', coalesce(c.amount, 0),
      'netAmount', case when c.status = 'paid' and c.refund_status is null then billing.guide_net(c.amount, c.gateway_fee) else 0 end
    ) as j
    from public.enrollments en
    join public.expeditions e on e.id = en.expedition_id
    left join lateral (select * from billing.charges c0 where c0.enrollment_id = en.id and c0.status <> 'failed'
                        order by c0.id desc limit 1) c on true
    left join billing.payouts p on p.id = c.payout_id
    where e.guide_id = v_uid::text
      and (en.status <> 'cancelled' or c.status = 'paid')
  ) x;
  return v_out;
end $$;

create or replace function public.pay_guide_payouts() returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare v_uid uuid := auth.uid(); k public.guide_pix_keys; v_out jsonb;
begin
  if v_uid is null then return '[]'::jsonb; end if;
  select * into k from public.guide_pix_keys where user_id = v_uid;
  select coalesce(jsonb_agg(jsonb_build_object(
      'id', p.id,
      'expeditionId', p.expedition_id,
      'expeditionTitle', coalesce(e.title, e.trail_name),
      'status', case p.status when 'blocked' then 'scheduled' else p.status end,
      'statusDetail', case when p.status = 'blocked' then p.status_detail
                           when p.status = 'processing' then 'Liberado: o Trekko envia o PIX pelo Mercado Pago'
                           when p.status = 'failed' then coalesce(p.status_detail, 'PIX não concluído') end,
      'pixKeyType', coalesce(p.pix_key_type, k.pix_key_type),
      'pixKey', coalesce(p.pix_key, k.pix_key_value),
      'scheduledDate', p.scheduled_for,
      'completedAt', p.completed_at,
      'grossAmount', p.gross,
      'gatewayFees', p.gateway_fees,
      'platformFee', p.platform_fee,
      'netAmount', p.net) order by p.scheduled_for desc, p.id desc), '[]'::jsonb) into v_out
    from billing.payouts p join public.expeditions e on e.id = p.expedition_id
   where p.guide_id = v_uid::text and p.status <> 'cancelled';
  return v_out;
end $$;

create or replace function public.pay_guide_stats() returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare v_uid uuid := auth.uid(); v_done numeric; v_pending numeric; v_sales numeric;
begin
  if v_uid is null then return null; end if;
  select coalesce(sum(net) filter (where status = 'completed'), 0),
         coalesce(sum(net) filter (where status in ('scheduled', 'blocked', 'processing', 'failed')), 0)
    into v_done, v_pending
    from billing.payouts where guide_id = v_uid::text;
  select coalesce(sum(amount), 0) into v_sales
    from billing.charges where guide_id = v_uid::text and status = 'paid' and refund_status is null;
  return jsonb_build_object('completedPayouts', v_done, 'pendingPayouts', v_pending, 'totalEarnings', v_sales);
end $$;

create or replace function public.pay_guide_verification() returns jsonb
language plpgsql stable security definer set search_path = public, billing, pg_temp as $$
declare k public.guide_pix_keys;
begin
  if auth.uid() is null then return null; end if;
  select * into k from public.guide_pix_keys where user_id = auth.uid();
  if not found then return jsonb_build_object('pixKey', null, 'pixKeyVerified', false, 'pixKeyStatus', null); end if;
  return jsonb_build_object(
    'pixKeyType', k.pix_key_type,
    'pixKey', k.pix_key_value,
    'pixKeyStatus', k.pix_key_status,
    'pixKeyVerified', k.pix_key_status = 'active',
    'ownershipConfirmed', k.ownership_confirmed_at is not null,
    'pixKeyHolderName', k.holder_name,
    'documentType', k.document_type,
    'documentNumber', k.document_number,
    'acceptedTermsAt', k.accepted_terms_at,
    'reviewNote', k.review_note,
    'complete', k.document_number is not null and k.accepted_terms_at is not null and k.holder_name is not null,
    'updatedAt', k.updated_at);
end $$;

create or replace function public.pay_guide_save_pix(
  p_document_type text, p_document_number text, p_pix_key_type text, p_pix_key text, p_holder_name text,
  p_accept_intermediation boolean, p_accept_payout boolean, p_accept_contestation boolean
) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare v_uid uuid := auth.uid(); v_doc text; v_key text; v_name text := btrim(coalesce(p_holder_name, ''));
begin
  if v_uid is null then return billing.err('login', 'Entre na sua conta.'); end if;
  if p_document_type not in ('cpf', 'cnpj') then return billing.err('doc_type', 'Escolha CPF ou CNPJ.'); end if;
  v_doc := billing.normalize_doc(p_document_type, p_document_number);
  if v_doc is null then return billing.err('doc', upper(p_document_type) || ' inválido. Confira os números.'); end if;
  if p_pix_key_type not in ('cpf', 'cnpj', 'email', 'phone', 'random') then return billing.err('key_type', 'Escolha o tipo da chave PIX.'); end if;
  v_key := billing.normalize_pix_key(p_pix_key_type, p_pix_key);
  if v_key is null then
    return billing.err('key', case p_pix_key_type
      when 'email' then 'E-mail da chave PIX inválido.'
      when 'phone' then 'Celular da chave PIX inválido: use DDD + número (11 dígitos).'
      when 'random' then 'Chave aleatória inválida: copie a chave completa do app do banco (formato 8-4-4-4-12).'
      else 'Chave PIX inválida.' end);
  end if;
  if p_pix_key_type in ('cpf', 'cnpj') and (p_pix_key_type <> p_document_type or v_key <> v_doc) then
    return billing.err('key_owner', 'A chave PIX de CPF/CNPJ precisa ser o mesmo documento informado acima.');
  end if;
  if length(v_name) < 3 or length(v_name) > 120 then return billing.err('holder', 'Informe o nome do titular como está no banco.'); end if;
  if not (coalesce(p_accept_intermediation, false) and coalesce(p_accept_payout, false) and coalesce(p_accept_contestation, false)) then
    return billing.err('terms', 'É preciso aceitar os três termos.');
  end if;
  insert into public.guide_pix_keys (user_id, pix_key_type, pix_key_value, holder_name, document_type, document_number,
                                     accepted_terms_at, terms_version)
  values (v_uid, p_pix_key_type, v_key, v_name, p_document_type, v_doc, now(), (billing.cfg()).terms_version)
  on conflict (user_id) do update
    set pix_key_type = excluded.pix_key_type, pix_key_value = excluded.pix_key_value,
        holder_name = excluded.holder_name, document_type = excluded.document_type,
        document_number = excluded.document_number, accepted_terms_at = excluded.accepted_terms_at,
        terms_version = excluded.terms_version;
  perform billing.audit('guide:' || v_uid, 'pix_key_saved', 'guide_pix_keys', v_uid::text,
                        jsonb_build_object('type', p_pix_key_type, 'doc_type', p_document_type));
  return jsonb_build_object('ok', true, 'success', true, 'verification', public.pay_guide_verification(),
    'message', 'Dados PIX salvos. O Trekko confere a titularidade antes do primeiro repasse.');
end $$;

-- ─── Funções do servidor (service_role) ─────────────────────────────────────
create or replace function public.svc_checkout_prepare(
  p_user_id uuid, p_user_email text, p_user_name text, p_expedition_id bigint, p_spots integer
) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare
  v_cfg billing.settings := billing.cfg();
  e public.expeditions; v_price numeric; v_amount numeric; v_trip date; v_today date := billing.today_brt();
  v_enr public.enrollments; v_chg billing.charges; v_old billing.charges; v_pending integer;
  v_cancel text; v_cancel_charge bigint;
begin
  if not v_cfg.payments_enabled then
    return billing.err('disabled', 'As reservas com pagamento pelo site abrem em breve. Nenhum valor foi cobrado.');
  end if;
  if (select count(*) from billing.charges where user_id = p_user_id and created_at > now() - interval '1 hour') >= 10 then
    return billing.err('rate', 'Muitas tentativas de gerar PIX. Tente de novo daqui a uma hora.');
  end if;
  if p_spots is null or p_spots < 1 or p_spots > v_cfg.max_spots_per_checkout then
    return billing.err('spots', format('Escolha de 1 a %s vagas.', v_cfg.max_spots_per_checkout));
  end if;
  select * into e from public.expeditions where id = p_expedition_id for update;
  if not found then return billing.err('not_found', 'Expedição não encontrada.'); end if;
  if e.status not in ('active', 'published') then return billing.err('unavailable', 'Esta expedição não está aceitando reservas.'); end if;
  if e.guide_id = p_user_id::text then return billing.err('own', 'Você é o guia desta expedição.'); end if;
  v_price := billing.price_value(e.price);
  if v_price is null or v_price <= 0 then return billing.err('free', 'Esta expedição é gratuita: use "Confirmar Inscrição".'); end if;
  v_trip := billing.trip_date(e.start_date);
  if v_trip < v_today then return billing.err('past', 'Esta expedição já aconteceu.'); end if;
  v_amount := round(v_price * p_spots, 2);
  if v_amount < v_cfg.min_charge then
    return billing.err('min', 'O valor mínimo para pagamento por PIX é ' || billing.brl(v_cfg.min_charge) || '.');
  end if;

  select * into v_enr from public.enrollments
   where expedition_id = e.id and user_id = p_user_id::text and status <> 'cancelled' for update;
  if found then
    if v_enr.status = 'confirmed' then
      return billing.err('already', 'Você já tem uma reserva confirmada nesta expedição.');
    end if;
    select * into v_old from billing.charges where enrollment_id = v_enr.id order by id desc limit 1 for update;
    if v_old.status = 'pending' and v_enr.hold_expires_at > now() + interval '2 minutes' then
      return jsonb_build_object('ok', true, 'reuse', true, 'enrollmentId', v_enr.id, 'chargeId', v_old.id,
        'amount', v_old.amount, 'spots', v_enr.spots, 'holdExpiresAt', v_enr.hold_expires_at,
        'mpOrderId', v_old.mp_order_id, 'ticketUrl', v_old.ticket_url,
        'pixPayload', v_old.pix_payload, 'pixImage', v_old.pix_image, 'pixExpiresAt', v_old.pix_expires_at,
        'env', v_old.mp_env);
    end if;
    update public.enrollments set status = 'cancelled', cancelled_by = 'system', cancel_reason = 'substituída por um novo PIX'
     where id = v_enr.id;
    if v_old.status = 'pending' then
      update billing.charges set status = 'expiring', updated_at = now() where id = v_old.id;
      v_cancel := v_old.mp_order_id; v_cancel_charge := v_old.id;
    elsif v_old.status = 'creating' then
      update billing.charges set status = 'failed', status_detail = 'substituída', updated_at = now() where id = v_old.id;
    end if;
  end if;

  select count(*) into v_pending from public.enrollments
   where user_id = p_user_id::text and status = 'pending_payment' and hold_expires_at > now();
  if v_pending >= v_cfg.max_pending_per_user then
    return billing.err('too_many', 'Você já tem PIX pendentes. Pague ou cancele em Minhas Reservas antes de gerar outro.');
  end if;

  begin
    insert into public.enrollments (expedition_id, user_id, user_name, user_email, spots, status,
                                    unit_price, amount, hold_expires_at)
    values (e.id, p_user_id::text, p_user_name, p_user_email, p_spots, 'pending_payment',
            v_price, v_amount, now() + make_interval(mins => v_cfg.hold_minutes))
    returning * into v_enr;
  exception when others then
    if sqlerrm like 'Vagas insuficientes%' then
      return billing.err('full', 'Não há vagas suficientes. Vagas disponíveis: ' ||
        (select available_spots from public.expeditions where id = e.id) || '.');
    end if;
    raise;
  end;
  insert into billing.charges (enrollment_id, expedition_id, user_id, guide_id, spots, unit_price, amount, mp_env, status)
  values (v_enr.id, e.id, p_user_id, e.guide_id, p_spots, v_price, v_amount, v_cfg.mp_env, 'creating')
  returning * into v_chg;
  perform billing.audit('traveler:' || p_user_id, 'checkout_prepared', 'charge', v_chg.id::text,
                        jsonb_build_object('expedition', e.id, 'spots', p_spots, 'amount', v_amount));
  return jsonb_build_object(
    'ok', true, 'reuse', false, 'enrollmentId', v_enr.id, 'chargeId', v_chg.id, 'amount', v_amount, 'spots', p_spots,
    'holdExpiresAt', v_enr.hold_expires_at, 'holdMinutes', v_cfg.hold_minutes, 'env', v_cfg.mp_env,
    'testAutopay', v_cfg.test_autopay,
    'description', left(format('Trekko - %s - %s - %s vaga(s)', coalesce(e.title, e.trail_name, 'Expedição'),
                               to_char(v_trip, 'DD/MM/YYYY'), p_spots), 200),
    'externalReference', format('trekko-enr-%s-chg-%s', v_enr.id, v_chg.id),
    'cancelMpOrderId', v_cancel, 'cancelChargeId', v_cancel_charge);
end $$;

create or replace function public.svc_checkout_attach(
  p_charge_id bigint, p_mp_order_id text, p_mp_payment_id text, p_ticket_url text,
  p_pix_payload text, p_pix_image text, p_pix_expires_at timestamptz
) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare c billing.charges;
begin
  update billing.charges
     set mp_order_id = coalesce(mp_order_id, p_mp_order_id),
         mp_payment_id = coalesce(p_mp_payment_id, mp_payment_id),
         ticket_url = coalesce(p_ticket_url, ticket_url),
         pix_payload = coalesce(p_pix_payload, pix_payload),
         pix_image = coalesce(p_pix_image, pix_image),
         pix_expires_at = coalesce(p_pix_expires_at, pix_expires_at),
         status = case when status = 'creating' then 'pending' else status end,
         updated_at = now()
   where id = p_charge_id
  returning * into c;
  if not found then return billing.err('not_found', 'Cobrança não encontrada.'); end if;
  return jsonb_build_object('ok', true, 'chargeId', c.id, 'status', c.status, 'enrollmentId', c.enrollment_id);
end $$;

create or replace function public.svc_checkout_fail(p_charge_id bigint, p_error text) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare v_enr bigint;
begin
  update billing.charges set status = 'failed', status_detail = left(p_error, 500), updated_at = now()
   where id = p_charge_id and status = 'creating'
  returning enrollment_id into v_enr;
  if v_enr is not null then
    update public.enrollments set status = 'cancelled', cancelled_by = 'system', cancel_reason = 'falha ao gerar o PIX'
     where id = v_enr and status = 'pending_payment';
  end if;
  return jsonb_build_object('ok', true);
end $$;

-- Situação para a tela do PIX (o servidor consulta o Mercado Pago quando shouldPoll = true)
create or replace function public.svc_charge_status(p_user_id uuid, p_enrollment_id bigint) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare v_enr public.enrollments; c billing.charges; v_poll boolean := false;
begin
  select * into v_enr from public.enrollments where id = p_enrollment_id;
  if not found or (p_user_id is not null and v_enr.user_id <> p_user_id::text) then
    return billing.err('not_found', 'Reserva não encontrada.');
  end if;
  select * into c from billing.charges where enrollment_id = v_enr.id and status <> 'failed' order by id desc limit 1 for update;
  if c.id is not null and c.status = 'pending' and c.mp_order_id is not null
     and (c.last_polled_at is null or c.last_polled_at < now() - interval '15 seconds')
     and (c.created_at < now() - interval '10 seconds' or c.pix_payload is null) then
    update billing.charges set last_polled_at = now() where id = c.id;
    v_poll := true;
  end if;
  return jsonb_build_object(
    'ok', true, 'enrollmentId', v_enr.id, 'enrollmentStatus', v_enr.status, 'spots', v_enr.spots,
    'holdExpiresAt', v_enr.hold_expires_at, 'chargeId', c.id, 'chargeStatus', c.status, 'amount', c.amount,
    'paidAt', c.paid_at, 'mpOrderId', c.mp_order_id, 'ticketUrl', case when c.status = 'pending' then c.ticket_url end,
    'pixPayload', case when c.status = 'pending' then c.pix_payload end,
    'pixImage', case when c.status = 'pending' then c.pix_image end,
    'pixExpiresAt', c.pix_expires_at, 'env', c.mp_env, 'shouldPoll', v_poll,
    'needsQr', c.status = 'pending' and c.pix_payload is null);
end $$;

-- Cobrança conhecida? (a notificação só é processada para orders criadas pelo Trekko)
create or replace function public.svc_charge_by_order(p_order_id text) returns jsonb
language sql stable security definer set search_path = billing, pg_temp as $$
  select coalesce((select jsonb_build_object('chargeId', c.id, 'status', c.status, 'refundStatus', c.refund_status)
                     from billing.charges c where c.mp_order_id = p_order_id), '{}'::jsonb)
$$;

-- Situação de uma order do Mercado Pago (lida da API, nunca do corpo da notificação).
-- Idempotente: cada mudança de situação de cada order é aplicada uma única vez.
create or replace function public.svc_apply_order(p_order jsonb, p_source text) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare
  v_cfg billing.settings := billing.cfg();
  c billing.charges; v_enr public.enrollments; e public.expeditions;
  v_id text := p_order ->> 'id';
  v_status text := lower(coalesce(p_order ->> 'status', ''));
  v_detail text := lower(coalesce(p_order ->> 'status_detail', ''));
  v_pay jsonb := p_order -> 'transactions' -> 'payments' -> 0;
  v_ref text := p_order ->> 'external_reference';
  v_ref_id bigint; v_event text; v_key text;
  v_refund_reason text; v_action text := 'none'; v_reinstated boolean := false; v_fee numeric;
begin
  if v_id is null or v_id = '' then return billing.err('input', 'order sem id'); end if;
  v_event := case
    when v_status = 'refunded' or (v_status = 'processed' and v_detail = 'refunded') then 'refunded'
    when v_status = 'processed' and v_detail = 'partially_refunded' then 'partially_refunded'
    when v_status = 'processed' then 'paid'
    when v_status = 'charged_back' then 'charged_back'
    when v_status = 'expired' then 'expired'
    when v_status in ('canceled', 'cancelled') then 'cancelled'
    when v_status = 'failed' then 'failed'
    else 'pending' end;

  select * into c from billing.charges where mp_order_id = v_id for update;
  if not found and v_ref ~ '^trekko-enr-\d+-chg-\d+$' then
    v_ref_id := substring(v_ref from 'chg-(\d+)$')::bigint;
    select * into c from billing.charges where id = v_ref_id and (mp_order_id is null or mp_order_id = v_id) for update;
    if found and c.mp_order_id is null then
      update billing.charges set mp_order_id = v_id, mp_payment_id = coalesce(mp_payment_id, v_pay ->> 'id') where id = c.id;
    end if;
  end if;
  if c.id is null then
    if v_event <> 'pending' then
      insert into billing.webhook_events (id, event, object_id, payload, result)
      values (format('mp:%s:%s', v_id, v_event), 'order.' || v_event, v_id, p_order, 'cobrança desconhecida')
      on conflict (id) do nothing;
    end if;
    return jsonb_build_object('ok', true, 'action', 'none', 'unknown', true);
  end if;
  if v_event = 'pending' then
    return jsonb_build_object('ok', true, 'action', 'none', 'chargeId', c.id, 'event', v_event);
  end if;

  v_key := format('mp:%s:%s', v_id, v_event);
  insert into billing.webhook_events (id, event, object_id, payload)
  values (v_key, 'order.' || v_event, v_id, jsonb_build_object('source', p_source, 'order', p_order))
  on conflict (id) do nothing;
  if not found then return jsonb_build_object('ok', true, 'duplicate', true, 'action', 'none', 'chargeId', c.id); end if;

  select * into v_enr from public.enrollments where id = c.enrollment_id for update;
  select * into e from public.expeditions where id = c.expedition_id;

  -- dinheiro recebido (também quando a primeira notícia já é o reembolso)
  if v_event in ('paid', 'refunded', 'partially_refunded', 'charged_back') and c.status <> 'paid' then
    v_fee := round(c.amount * v_cfg.gateway_fee_percent / 100, 2);
    update billing.charges
       set status = 'paid', paid_at = coalesce(paid_at, now()), gateway_fee = v_fee, net_value = amount - v_fee,
           mp_payment_id = coalesce(mp_payment_id, v_pay ->> 'id'), pix_image = null, updated_at = now()
     where id = c.id returning * into c;
    if v_event = 'paid' then
      if e.status = 'cancelled' then
        v_refund_reason := 'pagamento recebido de expedição cancelada';
      elsif v_enr.status = 'pending_payment' then
        update public.enrollments set status = 'confirmed', hold_expires_at = null where id = v_enr.id;
      elsif v_enr.status = 'cancelled' and v_enr.cancelled_by = 'system' then
        begin
          update public.enrollments set status = 'confirmed', hold_expires_at = null where id = v_enr.id;
          v_reinstated := true;
        exception when others then
          v_refund_reason := 'pagamento recebido depois do prazo e sem vagas';
        end;
      elsif v_enr.status = 'cancelled' then
        v_refund_reason := 'pagamento recebido depois do cancelamento';
      elsif exists (select 1 from billing.charges o where o.enrollment_id = v_enr.id and o.id <> c.id and o.status = 'paid') then
        v_refund_reason := 'pagamento em duplicidade';
      end if;
      if v_refund_reason is not null then
        update billing.charges set refund_status = 'requested', refund_value = amount, refund_reason = v_refund_reason,
               refund_requested_at = now(), updated_at = now()
         where id = c.id;
        v_action := 'refund';
      end if;
      perform billing.recalc_payout(c.expedition_id);
      perform billing.audit('mercadopago', 'payment_received', 'charge', c.id::text,
                            jsonb_build_object('order', v_id, 'reinstated', v_reinstated, 'refund', v_refund_reason));
    end if;
  elsif v_event = 'paid' then
    update billing.webhook_events set result = 'já pago' where id = v_key;
    return jsonb_build_object('ok', true, 'action', 'none', 'chargeId', c.id);
  end if;

  if v_event in ('refunded', 'charged_back') then
    update billing.charges
       set refund_status = 'done', refunded_at = coalesce(refunded_at, now()), refund_error = null,
           refund_value = coalesce(refund_value, amount),
           refund_reason = coalesce(refund_reason, case when v_event = 'charged_back'
                                                        then 'devolvido pelo banco de quem pagou (MED/contestação)'
                                                        else 'reembolso feito no painel do Mercado Pago' end),
           status_detail = case when v_event = 'charged_back' then 'devolução pelo banco de quem pagou' else status_detail end,
           updated_at = now()
     where id = c.id;
    if v_enr.status <> 'cancelled' then
      update public.enrollments set status = 'cancelled', cancelled_by = 'admin',
             cancel_reason = case when v_event = 'charged_back' then 'pagamento devolvido pelo banco' else 'reembolso pelo Mercado Pago' end
       where id = v_enr.id;
    end if;
    perform billing.recalc_payout(c.expedition_id);
    perform billing.audit('mercadopago', 'refund_done', 'charge', c.id::text, jsonb_build_object('order', v_id, 'event', v_event));
  elsif v_event = 'partially_refunded' then
    update billing.charges
       set refund_status = 'done', refunded_at = coalesce(refunded_at, now()),
           refund_reason = coalesce(refund_reason, 'reembolso parcial feito no painel do Mercado Pago'),
           status_detail = 'reembolso parcial — conferir repasse manualmente', updated_at = now()
     where id = c.id;
    perform billing.recalc_payout(c.expedition_id);
    perform billing.audit('mercadopago', 'refund_partial', 'charge', c.id::text, jsonb_build_object('order', v_id));
  elsif v_event in ('expired', 'cancelled', 'failed') then
    if c.status in ('creating', 'pending', 'expiring', 'cancelling') then
      update billing.charges
         set status = case when c.status = 'cancelling' then 'cancelled' when v_event = 'failed' then 'failed' else 'expired' end,
             status_detail = case when v_event = 'failed' then left('Mercado Pago: ' || coalesce(v_detail, 'falhou'), 500) else status_detail end,
             pix_image = null, updated_at = now()
       where id = c.id;
      if v_enr.status = 'pending_payment' then
        update public.enrollments set status = 'cancelled', cancelled_by = 'system',
               cancel_reason = case when v_event = 'expired' then 'PIX venceu' else 'PIX cancelado' end
         where id = v_enr.id;
      end if;
    end if;
  end if;

  update billing.webhook_events set result = v_action where id = v_key;
  select * into c from billing.charges where id = c.id;
  return jsonb_build_object('ok', true, 'action', v_action, 'event', v_event, 'chargeId', c.id, 'mpOrderId', c.mp_order_id,
                            'refundValue', c.refund_value, 'enrollmentId', c.enrollment_id);
end $$;

-- Notificações que não mudam nada (outros tópicos, orders desconhecidas) só ficam registradas
create or replace function public.svc_record_event(p_event_id text, p_event text, p_object_id text, p_payload jsonb) returns jsonb
language plpgsql security definer set search_path = billing, pg_temp as $$
begin
  insert into billing.webhook_events (id, event, object_id, payload, result) values (p_event_id, p_event, p_object_id, p_payload, 'registrado')
  on conflict (id) do nothing;
  return jsonb_build_object('ok', true, 'duplicate', not found);
end $$;

-- Cancelamento pelo viajante
create or replace function public.svc_cancel_request(p_user_id uuid, p_enrollment_id bigint, p_reason text) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare
  v_cfg billing.settings := billing.cfg();
  v_enr public.enrollments; e public.expeditions; c billing.charges;
  v_trip date; v_today date := billing.today_brt(); v_reason text := left(nullif(btrim(coalesce(p_reason, '')), ''), 300);
begin
  select * into v_enr from public.enrollments where id = p_enrollment_id for update;
  if not found or v_enr.user_id <> p_user_id::text then return billing.err('not_found', 'Reserva não encontrada.'); end if;
  if v_enr.status = 'cancelled' then return billing.err('already', 'Esta reserva já foi cancelada.'); end if;
  select * into e from public.expeditions where id = v_enr.expedition_id;
  v_trip := billing.trip_date(e.start_date);
  select * into c from billing.charges where enrollment_id = v_enr.id and status <> 'failed' order by id desc limit 1 for update;

  if c.id is null then
    if v_trip < v_today then return billing.err('past', 'Esta expedição já aconteceu.'); end if;
    delete from public.enrollments where id = v_enr.id;
    return jsonb_build_object('ok', true, 'success', true, 'kind', 'free', 'spots', v_enr.spots,
                              'message', 'Inscrição cancelada.');
  end if;

  if v_enr.status = 'pending_payment' then
    update public.enrollments set status = 'cancelled', cancelled_by = 'traveler',
           cancel_reason = coalesce(v_reason, 'cancelada antes do pagamento') where id = v_enr.id;
    if c.status = 'pending' then
      update billing.charges set status = 'cancelling', pix_image = null, updated_at = now() where id = c.id;
    elsif c.status = 'creating' then
      update billing.charges set status = 'failed', status_detail = 'cancelada antes de gerar', updated_at = now() where id = c.id;
    end if;
    perform billing.audit('traveler:' || p_user_id, 'cancel_pending', 'charge', c.id::text, null);
    return jsonb_build_object('ok', true, 'success', true, 'kind', case when c.status = 'pending' then 'cancel' else 'none' end,
      'chargeId', c.id, 'mpOrderId', c.mp_order_id, 'spots', v_enr.spots,
      'message', 'Reserva cancelada. O PIX gerado foi invalidado e nada foi cobrado.');
  end if;

  if c.status <> 'paid' then return billing.err('state', 'Não foi possível cancelar esta reserva agora. Tente de novo em alguns minutos.'); end if;
  if c.refund_status is not null then return billing.err('refund', 'O reembolso desta reserva já está em andamento.'); end if;
  if exists (select 1 from billing.disputes d where d.charge_id = c.id and d.status = 'open') then
    return billing.err('dispute', 'Esta reserva tem uma contestação em análise.');
  end if;
  if v_trip <= v_today then
    return billing.err('started', 'A expedição já começou ou aconteceu. Se houve problema, abra uma contestação em Minhas Reservas.');
  end if;

  update public.enrollments set status = 'cancelled', cancelled_by = 'traveler',
         cancel_reason = coalesce(v_reason, 'cancelada pelo viajante') where id = v_enr.id;
  if billing.refund_on_cancel(c.amount, c.paid_at, v_trip) > 0 then
    update billing.charges set refund_status = 'requested', refund_value = amount,
           refund_reason = case when v_trip - v_today >= v_cfg.refund_full_days
                                then format('cancelamento pelo viajante com %s dias ou mais de antecedência', v_cfg.refund_full_days)
                                else format('arrependimento em até %s dias da compra (CDC art. 49)', v_cfg.withdrawal_days) end,
           refund_requested_at = now(), updated_at = now()
     where id = c.id;
    perform billing.recalc_payout(e.id);
    perform billing.audit('traveler:' || p_user_id, 'cancel_refund', 'charge', c.id::text, jsonb_build_object('value', c.amount));
    return jsonb_build_object('ok', true, 'success', true, 'kind', 'refund', 'chargeId', c.id,
      'mpOrderId', c.mp_order_id, 'refundValue', c.amount, 'refundAmount', c.amount, 'spots', v_enr.spots,
      'message', 'Reserva cancelada. O reembolso integral de ' || billing.brl(c.amount) ||
                 ' volta por PIX para a conta que pagou, em geral em poucos minutos.');
  end if;
  perform billing.recalc_payout(e.id);
  perform billing.audit('traveler:' || p_user_id, 'cancel_no_refund', 'charge', c.id::text, null);
  return jsonb_build_object('ok', true, 'success', true, 'kind', 'retained', 'chargeId', c.id, 'refundAmount', 0,
    'spots', v_enr.spots,
    'message', format('Reserva cancelada. Como faltavam menos de %s dias para a expedição, não há reembolso (Termos de Uso, cancelamento).',
                      v_cfg.refund_full_days));
end $$;

-- Resultado do cancelamento do PIX no Mercado Pago
create or replace function public.svc_charge_voided(p_charge_id bigint, p_ok boolean, p_error text) returns jsonb
language plpgsql security definer set search_path = billing, pg_temp as $$
begin
  if p_ok then
    update billing.charges set status = case when status = 'cancelling' then 'cancelled' when status = 'expiring' then 'expired' else status end,
           pix_image = null, last_delete_at = now(), status_detail = null, updated_at = now()
     where id = p_charge_id;
  else
    update billing.charges set last_delete_at = now(), status_detail = left('falha ao cancelar o PIX: ' || coalesce(p_error, ''), 500),
           updated_at = now()
     where id = p_charge_id;
  end if;
  return jsonb_build_object('ok', true);
end $$;

-- Reembolso: reserva o envio (evita mandar duas vezes) e registra o resultado
create or replace function public.svc_refund_begin(p_charge_id bigint) returns jsonb
language plpgsql security definer set search_path = billing, pg_temp as $$
declare c billing.charges;
begin
  update billing.charges set refund_status = 'sending', refund_sent_at = now(), refund_attempts = refund_attempts + 1, updated_at = now()
   where id = p_charge_id and status = 'paid' and mp_order_id is not null
     and (refund_status = 'requested'
          or (refund_status = 'failed' and refund_attempts < 6 and coalesce(refund_sent_at, 'epoch') < now() - interval '1 hour')
          or (refund_status = 'sending' and refund_sent_at < now() - interval '15 minutes'))
  returning * into c;
  if not found then return jsonb_build_object('ok', false); end if;
  return jsonb_build_object('ok', true, 'chargeId', c.id, 'mpOrderId', c.mp_order_id, 'value', c.refund_value,
                            'amount', c.amount);
end $$;

-- p_done: o Mercado Pago já concluiu; p_definitive: recusa que não adianta repetir (o Trekko resolve à mão)
create or replace function public.svc_refund_mark(p_charge_id bigint, p_ok boolean, p_error text, p_done boolean, p_definitive boolean)
returns jsonb
language plpgsql security definer set search_path = billing, pg_temp as $$
begin
  if p_ok then
    update billing.charges
       set refund_status = case when p_done or refund_status = 'done' then 'done' else 'processing' end,
           refunded_at = case when p_done then coalesce(refunded_at, now()) else refunded_at end,
           refund_error = null, updated_at = now()
     where id = p_charge_id;
    if p_done then perform billing.audit('mercadopago', 'refund_done', 'charge', p_charge_id::text, null); end if;
  else
    update billing.charges set refund_status = case when refund_status = 'done' then 'done' else 'failed' end,
           refund_attempts = case when p_definitive then greatest(refund_attempts, 6) else refund_attempts end,
           refund_error = left(coalesce(p_error, 'erro'), 500), updated_at = now()
     where id = p_charge_id;
    perform billing.audit('mercadopago', 'refund_failed', 'charge', p_charge_id::text,
                          jsonb_build_object('error', left(coalesce(p_error, ''), 300), 'definitive', p_definitive));
  end if;
  return jsonb_build_object('ok', true);
end $$;

-- Guia cancela a expedição: reembolso integral a todos que pagaram (inclusive quem já tinha desistido)
create or replace function public.svc_guide_cancel_expedition(p_user_id uuid, p_expedition_id bigint, p_reason text) returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare
  e public.expeditions; r record; v_refunds jsonb := '[]'; v_cancels jsonb := '[]'; v_free integer := 0;
begin
  select * into e from public.expeditions where id = p_expedition_id for update;
  if not found or e.guide_id <> p_user_id::text then return billing.err('not_found', 'Expedição não encontrada.'); end if;
  if e.status = 'cancelled' then return billing.err('already', 'Esta expedição já foi cancelada.'); end if;
  if exists (select 1 from billing.payouts p where p.expedition_id = e.id and p.status in ('processing', 'completed')) then
    return billing.err('paid_out', 'Esta expedição já teve repasse liberado. Fale com o Trekko pelo contato do site.');
  end if;
  update public.expeditions set status = 'cancelled', cancelled_at = now(),
         cancel_reason = left(coalesce(nullif(btrim(p_reason), ''), 'cancelada pelo guia'), 300)
   where id = e.id;
  for r in select en.id as enr_id, en.status as enr_status from public.enrollments en
            where en.expedition_id = e.id and en.status <> 'cancelled' for update loop
    update public.enrollments set status = 'cancelled', cancelled_by = 'guide', cancel_reason = 'expedição cancelada pelo guia'
     where id = r.enr_id;
    if not exists (select 1 from billing.charges c where c.enrollment_id = r.enr_id) then v_free := v_free + 1; end if;
  end loop;
  for r in select c.* from billing.charges c where c.expedition_id = e.id for update loop
    if r.status = 'paid' and r.refund_status is null then
      update billing.charges set refund_status = 'requested', refund_value = amount, refund_reason = 'expedição cancelada pelo guia',
             refund_requested_at = now(), updated_at = now() where id = r.id;
      v_refunds := v_refunds || jsonb_build_object('chargeId', r.id, 'mpOrderId', r.mp_order_id, 'value', r.amount);
    elsif r.status = 'pending' then
      update billing.charges set status = 'cancelling', pix_image = null, updated_at = now() where id = r.id;
      v_cancels := v_cancels || jsonb_build_object('chargeId', r.id, 'mpOrderId', r.mp_order_id);
    elsif r.status = 'creating' then
      update billing.charges set status = 'failed', status_detail = 'expedição cancelada', updated_at = now() where id = r.id;
    end if;
  end loop;
  perform billing.recalc_payout(e.id);
  perform billing.audit('guide:' || p_user_id, 'expedition_cancelled', 'expedition', e.id::text,
                        jsonb_build_object('refunds', jsonb_array_length(v_refunds), 'cancels', jsonb_array_length(v_cancels)));
  return jsonb_build_object('ok', true, 'refunds', v_refunds, 'cancels', v_cancels, 'freeCancelled', v_free,
    'message', case when jsonb_array_length(v_refunds) > 0
                    then format('Expedição cancelada. %s reserva(s) paga(s) recebem reembolso integral por PIX.', jsonb_array_length(v_refunds))
                    else 'Expedição cancelada.' end);
end $$;

-- ─── Rotina (a cada 10 minutos) ─────────────────────────────────────────────
create or replace function public.svc_routine_begin() returns jsonb
language plpgsql security definer set search_path = billing, pg_temp as $$
declare v_id bigint;
begin
  perform pg_advisory_xact_lock(hashtext('trekko_billing_routine'));
  if exists (select 1 from billing.routine_runs where started_at > now() - interval '50 seconds') then
    return jsonb_build_object('ok', false, 'skip', true);
  end if;
  insert into billing.routine_runs default values returning id into v_id;
  delete from billing.routine_runs where started_at < now() - interval '30 days';
  return jsonb_build_object('ok', true, 'runId', v_id);
end $$;

create or replace function public.svc_routine_end(p_run_id bigint, p_summary jsonb) returns jsonb
language sql security definer set search_path = billing, pg_temp as $$
  update billing.routine_runs set finished_at = now(), summary = p_summary where id = p_run_id;
  select jsonb_build_object('ok', true);
$$;

create or replace function public.svc_due_work() returns jsonb
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare
  v_cfg billing.settings := billing.cfg();
  r record; k public.guide_pix_keys; p billing.payouts; e public.expeditions;
  v_cancels jsonb := '[]'; v_refunds jsonb := '[]'; v_polls jsonb := '[]';
  v_expired integer := 0; v_ready integer := 0; v_blocked integer := 0; v_detail text;
begin
  -- 1) PIX não pago no prazo: libera a vaga e marca a cobrança para cancelar no Mercado Pago
  for r in select en.id as enr_id, c.id as chg_id, c.status as chg_status
             from public.enrollments en join billing.charges c on c.enrollment_id = en.id
            where en.status = 'pending_payment' and en.hold_expires_at < now() and c.status in ('pending', 'creating')
            for update of en, c skip locked loop
    update public.enrollments set status = 'cancelled', cancelled_by = 'system', cancel_reason = 'prazo do PIX expirou'
     where id = r.enr_id;
    if r.chg_status = 'pending' then
      update billing.charges set status = 'expiring', pix_image = null, updated_at = now() where id = r.chg_id;
    else
      update billing.charges set status = 'failed', status_detail = 'expirou antes de gerar o PIX', updated_at = now() where id = r.chg_id;
    end if;
    v_expired := v_expired + 1;
  end loop;
  update billing.charges set status = 'failed', status_detail = 'não concluída', updated_at = now()
   where status = 'creating' and created_at < now() - interval '15 minutes';

  -- 2) PIX a cancelar no Mercado Pago (vencidos ou desistências)
  for r in select c.id, c.mp_order_id from billing.charges c
            where c.status in ('expiring', 'cancelling') and c.mp_order_id is not null
              and (c.last_delete_at is null or c.last_delete_at < now() - interval '10 minutes')
            order by c.id limit 50 loop
    v_cancels := v_cancels || jsonb_build_object('chargeId', r.id, 'mpOrderId', r.mp_order_id);
  end loop;

  -- 3) reembolsos a enviar (ou reenviar)
  for r in select c.id from billing.charges c
            where c.status = 'paid' and c.mp_order_id is not null
              and (c.refund_status = 'requested'
                   or (c.refund_status = 'failed' and c.refund_attempts < 6 and coalesce(c.refund_sent_at, 'epoch') < now() - interval '1 hour')
                   or (c.refund_status = 'sending' and c.refund_sent_at < now() - interval '15 minutes'))
            order by c.id limit 50 loop
    v_refunds := v_refunds || jsonb_build_object('chargeId', r.id);
  end loop;

  -- 4) consultas ao Mercado Pago: PIX em aberto (caso a notificação não chegue) e reembolsos em andamento
  for r in select c.id, c.mp_order_id from billing.charges c
            where c.mp_order_id is not null
              and ((c.status = 'pending' and c.created_at < now() - interval '2 minutes')
                   or (c.status = 'paid' and c.refund_status = 'processing' and c.refund_sent_at < now() - interval '5 minutes'))
              and (c.last_polled_at is null or c.last_polled_at < now() - interval '9 minutes')
            order by c.id limit 50 for update skip locked loop
    update billing.charges set last_polled_at = now() where id = r.id;
    v_polls := v_polls || jsonb_build_object('chargeId', r.id, 'mpOrderId', r.mp_order_id);
  end loop;

  -- 5) repasse que falhou e cuja chave foi aprovada de novo: volta para a fila
  for r in select p0.* from billing.payouts p0 join public.guide_pix_keys k0 on k0.user_id::text = p0.guide_id
            where p0.status = 'failed' and p0.attempts < 5 and k0.pix_key_status = 'active' and k0.reviewed_at > p0.failed_at
            for update of p0 skip locked loop
    update billing.payouts set status = 'cancelled', status_detail = 'substituído por novo repasse', updated_at = now() where id = r.id;
    update billing.charges set payout_id = null where payout_id = r.id;
    perform billing.recalc_payout(r.expedition_id);
  end loop;

  -- 6) repasses vencidos: com a chave aprovada, ficam liberados para o Trekko pagar (billing.repasses_a_pagar)
  if v_cfg.payouts_enabled then
    for r in select p0.id, p0.expedition_id from billing.payouts p0
              where p0.status in ('scheduled', 'blocked') and p0.scheduled_for <= now()
              order by p0.scheduled_for limit 100 loop
      perform billing.recalc_payout(r.expedition_id);
      select * into p from billing.payouts where id = r.id for update;
      if p.status not in ('scheduled', 'blocked') then continue; end if;
      if p.net <= 0 then
        update billing.payouts set status = 'cancelled', status_detail = 'valor líquido zero', updated_at = now() where id = p.id;
        update billing.charges set payout_id = null where payout_id = p.id;
        continue;
      end if;
      k := null;
      begin
        select * into k from public.guide_pix_keys where user_id = p.guide_id::uuid;
      exception when invalid_text_representation then k := null;
      end;
      v_detail := case
        when k.user_id is null then 'Cadastre seus dados PIX no painel Financeiro'
        when k.document_number is null or k.accepted_terms_at is null or k.holder_name is null
          then 'Complete os dados PIX (CPF/CNPJ, titular e termos) no painel Financeiro'
        when k.pix_key_status = 'inactive' then 'Chave PIX recusada: atualize os dados PIX'
        when k.pix_key_status <> 'active' then 'Chave PIX em análise pelo Trekko'
      end;
      if v_detail is not null then
        update billing.payouts set status = 'blocked', status_detail = v_detail, updated_at = now() where id = p.id;
        v_blocked := v_blocked + 1;
      else
        select * into e from public.expeditions where id = p.expedition_id;
        update billing.payouts
           set status = 'processing', requested_at = now(), attempts = attempts + 1, status_detail = null,
               pix_key_type = k.pix_key_type, pix_key = k.pix_key_value, document_number = k.document_number,
               holder_name = k.holder_name, mp_env = v_cfg.mp_env,
               external_reference = format('trekko-repasse-%s-%s', p.id, p.attempts + 1), updated_at = now()
         where id = p.id;
        perform billing.audit('system', 'payout_released', 'payout', p.id::text, jsonb_build_object('net', p.net));
        v_ready := v_ready + 1;
      end if;
    end loop;
  end if;

  return jsonb_build_object('ok', true, 'expired', v_expired, 'cancels', v_cancels, 'refunds', v_refunds, 'polls', v_polls,
                            'payoutsReady', v_ready, 'payoutsBlocked', v_blocked,
                            'payoutsToPay', (select count(*) from billing.payouts where status = 'processing'));
end $$;

create or replace function public.svc_health() returns jsonb
language sql stable security definer set search_path = billing, pg_temp as $$
  select jsonb_build_object(
    'paymentsEnabled', s.payments_enabled, 'payoutsEnabled', s.payouts_enabled, 'env', s.mp_env,
    'testAutopay', s.test_autopay, 'gatewayFeePercent', s.gateway_fee_percent,
    'pendingCharges', (select count(*) from billing.charges where status = 'pending'),
    'refundsPending', (select count(*) from billing.charges where refund_status in ('requested', 'sending', 'processing', 'failed')),
    'refundsFailed', (select count(*) from billing.charges where refund_status = 'failed' and refund_attempts >= 6),
    'payoutsToPay', (select count(*) from billing.payouts where status = 'processing'),
    'payoutsBlocked', (select count(*) from billing.payouts where status = 'blocked'),
    'payoutsFailed', (select count(*) from billing.payouts where status = 'failed'),
    'disputesOpen', (select count(*) from billing.disputes where status = 'open'),
    'lastRoutineAt', (select max(started_at) from billing.routine_runs),
    'lastWebhookAt', (select max(received_at) from billing.webhook_events))
  from billing.settings s where s.id
$$;

-- ─── Administração (SQL Editor) ─────────────────────────────────────────────
create or replace function billing.ativar_pagamentos(p_ativo boolean) returns text
language sql security definer set search_path = billing, pg_temp as $$
  update billing.settings set payments_enabled = p_ativo, updated_at = now() where id;
  select case when p_ativo then 'Pagamentos pelo site ATIVADOS' else 'Pagamentos pelo site DESATIVADOS' end;
$$;

create or replace function billing.ativar_arrependimento(p_ativo boolean, p_dias integer default 7, p_horas_antes integer default 48) returns text
language sql security definer set search_path = billing, pg_temp as $$
  update billing.settings set withdrawal_enabled = p_ativo, withdrawal_days = p_dias, withdrawal_min_hours = p_horas_antes, updated_at = now() where id;
  select case when p_ativo then format('Arrependimento ATIVADO: reembolso integral em até %s dias da compra, se faltarem %s h ou mais', p_dias, p_horas_antes)
              else 'Arrependimento DESATIVADO: vale só a regra dos dias antes da expedição' end;
$$;

-- 'test' (credenciais de teste) ou 'production' (credenciais de produção). Tem de bater com o segredo MERCADOPAGO_ENV.
create or replace function billing.definir_ambiente(p_env text) returns text
language plpgsql security definer set search_path = billing, pg_temp as $$
begin
  if p_env not in ('test', 'production') then raise exception 'Use test ou production'; end if;
  update billing.settings set mp_env = p_env, updated_at = now() where id;
  return 'Ambiente do Mercado Pago: ' || p_env || ' (confira o segredo MERCADOPAGO_ENV e o Access Token da função pagamentos)';
end $$;

-- Ambiente de testes: com true, o Mercado Pago aprova sozinho cada PIX de teste (pagador "APRO")
create or replace function billing.aprovar_pix_de_teste(p_ativo boolean) returns text
language sql security definer set search_path = billing, pg_temp as $$
  update billing.settings set test_autopay = p_ativo, updated_at = now() where id;
  select case when p_ativo then 'Teste: os PIX de teste são aprovados automaticamente pelo Mercado Pago'
              else 'Teste: os PIX de teste ficam pendentes até vencer ou ser cancelados' end;
$$;

create or replace function billing.definir_tarifa_pix(p_percentual numeric) returns text
language plpgsql security definer set search_path = billing, pg_temp as $$
begin
  if p_percentual is null or p_percentual < 0 or p_percentual > 10 then raise exception 'Percentual entre 0 e 10'; end if;
  update billing.settings set gateway_fee_percent = round(p_percentual, 2), updated_at = now() where id;
  perform billing.audit('admin', 'gateway_fee_changed', 'settings', null, jsonb_build_object('percent', p_percentual));
  return format('Tarifa do PIX: %s%% (vale para os próximos pagamentos)', round(p_percentual, 2));
end $$;

create or replace function billing.aprovar_chave_pix(p_user uuid, p_nota text default null) returns text
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare k public.guide_pix_keys;
begin
  select * into k from public.guide_pix_keys where user_id = p_user for update;
  if not found then raise exception 'Este usuário não tem chave PIX cadastrada'; end if;
  if k.document_number is null or k.accepted_terms_at is null or k.holder_name is null then
    raise exception 'Faltam CPF/CNPJ, titular ou aceite dos termos: o guia precisa salvar os Dados PIX no painel Financeiro';
  end if;
  update public.guide_pix_keys set pix_key_status = 'active', reviewed_at = now(), review_note = p_nota where user_id = p_user;
  perform billing.audit('admin', 'pix_key_approved', 'guide_pix_keys', p_user::text, jsonb_build_object('nota', p_nota));
  return 'Chave PIX aprovada; repasses retidos são liberados na próxima rotina';
end $$;

create or replace function billing.recusar_chave_pix(p_user uuid, p_motivo text) returns text
language plpgsql security definer set search_path = public, billing, pg_temp as $$
begin
  update public.guide_pix_keys set pix_key_status = 'inactive', reviewed_at = now(), review_note = p_motivo where user_id = p_user;
  if not found then raise exception 'Chave não encontrada'; end if;
  perform billing.audit('admin', 'pix_key_refused', 'guide_pix_keys', p_user::text, jsonb_build_object('motivo', p_motivo));
  return 'Chave PIX recusada';
end $$;

-- Depois de enviar o PIX ao guia pelo app do Mercado Pago (confira que o nome do recebedor é o titular cadastrado)
create or replace function billing.marcar_repasse_pago(p_id bigint, p_comprovante text default null) returns text
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare p billing.payouts;
begin
  select * into p from billing.payouts where id = p_id for update;
  if not found then raise exception 'Repasse % não encontrado', p_id; end if;
  if p.status <> 'processing' then raise exception 'O repasse % está "%": só repasses liberados (processing) podem ser marcados como pagos', p_id, p.status; end if;
  update billing.payouts set status = 'completed', completed_at = now(), status_detail = null,
         transfer_ref = left(nullif(btrim(coalesce(p_comprovante, '')), ''), 200), updated_at = now()
   where id = p_id;
  update public.guide_pix_keys set ownership_confirmed_at = coalesce(ownership_confirmed_at, now()), pix_key_verified = true
   where user_id::text = p.guide_id and pix_key_value = p.pix_key;
  perform billing.audit('admin', 'payout_paid', 'payout', p_id::text, jsonb_build_object('net', p.net, 'ref', p_comprovante));
  return format('Repasse %s de %s marcado como pago', p_id, billing.brl(p.net));
end $$;

-- PIX ao guia não saiu (chave inexistente, titular diferente...). Com p_recusar_chave, o guia precisa cadastrar outra chave;
-- depois da nova aprovação, o repasse volta para a fila sozinho.
create or replace function billing.marcar_repasse_falhou(p_id bigint, p_motivo text, p_recusar_chave boolean default false) returns text
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare p billing.payouts;
begin
  select * into p from billing.payouts where id = p_id for update;
  if not found then raise exception 'Repasse % não encontrado', p_id; end if;
  if p.status <> 'processing' then raise exception 'O repasse % está "%": só repasses liberados (processing) podem falhar', p_id, p.status; end if;
  update billing.payouts set status = 'failed', failed_at = now(),
         status_detail = left(coalesce(nullif(btrim(p_motivo), ''), 'PIX não concluído'), 500), updated_at = now()
   where id = p_id;
  if p_recusar_chave then
    update public.guide_pix_keys set pix_key_status = 'inactive', reviewed_at = now(), review_note = p_motivo
     where user_id::text = p.guide_id;
  end if;
  perform billing.audit('admin', 'payout_failed', 'payout', p_id::text, jsonb_build_object('motivo', p_motivo, 'recusar_chave', p_recusar_chave));
  return format('Repasse %s marcado como não concluído%s', p_id, case when p_recusar_chave then '; chave PIX recusada' else '' end);
end $$;

create or replace function billing.resolver_contestacao(p_id bigint, p_decisao text, p_nota text default null) returns text
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare d billing.disputes; c billing.charges;
begin
  if p_decisao not in ('reembolsar', 'liberar') then raise exception 'Decisão deve ser reembolsar ou liberar'; end if;
  select * into d from billing.disputes where id = p_id for update;
  if not found or d.status <> 'open' then raise exception 'Contestação não encontrada ou já resolvida'; end if;
  select * into c from billing.charges where id = d.charge_id for update;
  if p_decisao = 'reembolsar' then
    if c.payout_id is not null and exists (select 1 from billing.payouts p where p.id = c.payout_id and p.status in ('processing', 'completed')) then
      raise exception 'Esta cobrança já entrou em repasse; resolva manualmente no Mercado Pago';
    end if;
    update billing.disputes set status = 'refunded', resolution_note = p_nota, resolved_at = now() where id = p_id;
    update billing.charges set refund_status = 'requested', refund_value = amount,
           refund_reason = 'contestação aceita: ' || d.reason, refund_requested_at = now(), updated_at = now()
     where id = c.id;
  else
    update billing.disputes set status = 'rejected', resolution_note = p_nota, resolved_at = now() where id = p_id;
  end if;
  perform billing.recalc_payout(c.expedition_id);
  perform billing.audit('admin', 'dispute_' || p_decisao, 'dispute', p_id::text, jsonb_build_object('nota', p_nota));
  return case when p_decisao = 'reembolsar' then 'Reembolso integral pedido; sai na próxima rotina'
              else 'Contestação recusada; o valor volta para o repasse do guia' end;
end $$;

create or replace function billing.reembolsar_reserva(p_enrollment_id bigint, p_motivo text) returns text
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare c billing.charges;
begin
  select * into c from billing.charges where enrollment_id = p_enrollment_id and status = 'paid' order by id desc limit 1 for update;
  if not found then raise exception 'Reserva sem pagamento'; end if;
  if c.refund_status is not null then raise exception 'Reembolso já pedido (%).', c.refund_status; end if;
  if c.payout_id is not null and exists (select 1 from billing.payouts p where p.id = c.payout_id and p.status in ('processing', 'completed')) then
    raise exception 'Esta cobrança já entrou em repasse; resolva manualmente no Mercado Pago';
  end if;
  update billing.charges set refund_status = 'requested', refund_value = amount, refund_reason = coalesce(p_motivo, 'reembolso pelo Trekko'),
         refund_requested_at = now(), updated_at = now() where id = c.id;
  update public.enrollments set status = 'cancelled', cancelled_by = 'admin', cancel_reason = coalesce(p_motivo, 'reembolso pelo Trekko')
   where id = p_enrollment_id and status <> 'cancelled';
  perform billing.recalc_payout(c.expedition_id);
  perform billing.audit('admin', 'refund_requested', 'charge', c.id::text, jsonb_build_object('motivo', p_motivo));
  return 'Reembolso integral de ' || billing.brl(c.amount) || ' pedido; sai na próxima rotina';
end $$;

-- Reembolso recusado pelo Mercado Pago (ex.: mais de 180 dias) e devolvido à mão pelo Trekko
create or replace function billing.marcar_reembolso_manual(p_enrollment_id bigint, p_comprovante text) returns text
language plpgsql security definer set search_path = public, billing, pg_temp as $$
declare c billing.charges;
begin
  select * into c from billing.charges where enrollment_id = p_enrollment_id and status = 'paid' order by id desc limit 1 for update;
  if not found then raise exception 'Reserva sem pagamento'; end if;
  if c.refund_status is null or c.refund_status = 'done' then raise exception 'Não há reembolso em aberto nesta reserva'; end if;
  update billing.charges set refund_status = 'done', refunded_at = now(), refund_error = null,
         status_detail = left('reembolso manual: ' || coalesce(p_comprovante, ''), 500), updated_at = now()
   where id = c.id;
  perform billing.recalc_payout(c.expedition_id);
  perform billing.audit('admin', 'refund_manual', 'charge', c.id::text, jsonb_build_object('ref', p_comprovante));
  return 'Reembolso marcado como feito à mão';
end $$;

create or replace view billing.painel_chaves_pix as
  select k.user_id, u.email, k.holder_name as titular, k.document_type as tipo_doc, k.document_number as documento,
         k.pix_key_type as tipo_chave, k.pix_key_value as chave, k.pix_key_status as status, k.review_note as nota,
         k.accepted_terms_at as aceite_termos, k.ownership_confirmed_at as titularidade_confirmada, k.updated_at as atualizado_em,
         (select count(*) from billing.payouts p where p.guide_id = k.user_id::text and p.status = 'blocked') as repasses_retidos
    from public.guide_pix_keys k left join auth.users u on u.id = k.user_id
   order by (k.pix_key_status = 'pending') desc, k.updated_at desc;

create or replace view billing.painel_contestacoes as
  select d.id, d.status, d.reason as motivo, d.description as relato, d.created_at as aberta_em,
         e.id as expedicao_id, coalesce(e.title, e.trail_name) as expedicao, e.start_date as data_expedicao, e.guide_name as guia,
         en.user_name as viajante, en.user_email as email_viajante, c.amount as valor, d.resolution_note as nota, d.resolved_at as resolvida_em
    from billing.disputes d
    join billing.charges c on c.id = d.charge_id
    join public.enrollments en on en.id = d.enrollment_id
    join public.expeditions e on e.id = d.expedition_id
   order by (d.status = 'open') desc, d.created_at desc;

-- Lista do que pagar agora (PIX para o guia pelo app do Mercado Pago; depois billing.marcar_repasse_pago(id, 'E2E...'))
create or replace view billing.repasses_a_pagar as
  select p.id, p.net as valor_pix, p.holder_name as titular, p.document_number as documento, p.pix_key_type as tipo_chave,
         p.pix_key as chave_pix, coalesce(e.title, e.trail_name) as expedicao, e.start_date as data_expedicao,
         e.guide_name as guia, p.gross as bruto, p.gateway_fees as tarifas_pix, p.platform_fee as taxa_trekko,
         p.requested_at as liberado_em, p.external_reference as referencia
    from billing.payouts p join public.expeditions e on e.id = p.expedition_id
   where p.status = 'processing'
   order by p.requested_at;

create or replace view billing.painel_repasses as
  select p.id, p.status, p.status_detail as detalhe, p.scheduled_for as previsto_para, p.requested_at as liberado_em,
         p.completed_at as pago_em, coalesce(e.title, e.trail_name) as expedicao, e.guide_name as guia,
         p.gross as bruto, p.gateway_fees as tarifas_pix, p.platform_fee as taxa_trekko, p.net as liquido,
         p.holder_name as titular, p.pix_key_type as tipo_chave, p.pix_key as chave_pix, p.transfer_ref as comprovante,
         p.attempts as tentativas
    from billing.payouts p join public.expeditions e on e.id = p.expedition_id
   where p.status <> 'cancelled'
   order by p.scheduled_for desc;

create or replace view billing.painel_cobrancas as
  select c.id, c.status, c.amount as valor, c.gateway_fee as tarifa_pix, c.refund_status as reembolso, c.refund_value as valor_reembolso,
         c.refund_reason as motivo_reembolso, c.refund_error as erro_reembolso, c.paid_at as pago_em, c.created_at as criada_em,
         coalesce(e.title, e.trail_name) as expedicao, en.id as reserva_id, en.user_name as viajante, en.status as status_reserva,
         c.mp_order_id, c.mp_env as ambiente, c.payout_id as repasse
    from billing.charges c
    join public.expeditions e on e.id = c.expedition_id
    join public.enrollments en on en.id = c.enrollment_id
   order by c.created_at desc;

-- ─── Permissões ─────────────────────────────────────────────────────────────
do $$
declare f record;
begin
  -- funções auxiliares e de administração: ninguém de fora
  for f in select p.oid::regprocedure as sig from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where n.nspname = 'billing' loop
    execute format('revoke all on function %s from public', f.sig);
  end loop;
  for f in select p.oid::regprocedure as sig, p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where n.nspname = 'public' and (p.proname like 'pay\_%' or p.proname like 'svc\_%'
                                            or p.proname in ('enrollments_guard_insert', 'enrollments_status_change', 'enrollments_guard_delete',
                                                             'expeditions_guard_update', 'expeditions_guard_delete', 'guide_pix_keys_guard')) loop
    execute format('revoke all on function %s from public', f.sig);
    if exists (select 1 from pg_roles where rolname = 'anon') then
      execute format('revoke all on function %s from anon, authenticated, service_role', f.sig);
      if f.proname like 'pay\_%' then
        execute format('grant execute on function %s to authenticated, service_role', f.sig);
      elsif f.proname like 'svc\_%' then
        execute format('grant execute on function %s to service_role', f.sig);
      end if;
    end if;
  end loop;
  if exists (select 1 from pg_roles where rolname = 'anon') then
    execute 'grant execute on function public.pay_public_settings() to anon';
  end if;
end $$;

commit;

notify pgrst, 'reload schema';
