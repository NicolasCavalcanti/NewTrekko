-- SQL aplicado em produção em 25/11/2026 (copiado do doc claude/supabase-tabelas-25nov2026.md)
begin;

create table if not exists public.enrollments (
  id bigserial primary key,
  expedition_id bigint not null references public.expeditions(id) on delete cascade,
  user_id text not null,
  user_name text,
  user_email text,
  spots integer not null default 1 check (spots between 1 and 20),
  status text not null default 'confirmed' check (status in ('confirmed', 'pending_payment', 'cancelled')),
  created_at timestamptz default now(),
  unique (expedition_id, user_id)
);

alter table public.enrollments enable row level security;

drop policy if exists "Users can read own enrollments" on public.enrollments;
create policy "Users can read own enrollments" on public.enrollments
  for select to authenticated
  using (auth.uid()::text = user_id);

drop policy if exists "Guides can read expedition enrollments" on public.enrollments;
create policy "Guides can read expedition enrollments" on public.enrollments
  for select to authenticated
  using (exists (select 1 from public.expeditions e
                 where e.id = enrollments.expedition_id and e.guide_id = auth.uid()::text));

drop policy if exists "Users can insert own enrollments" on public.enrollments;
create policy "Users can insert own enrollments" on public.enrollments
  for insert to authenticated
  with check (auth.uid()::text = user_id);

drop policy if exists "Users can delete own enrollments" on public.enrollments;
create policy "Users can delete own enrollments" on public.enrollments
  for delete to authenticated
  using (auth.uid()::text = user_id);

create or replace function public.enrollments_reserve_spots() returns trigger
language plpgsql security definer set search_path = public as $$
declare v_spots integer;
begin
  if new.status = 'cancelled' then return new; end if;
  select available_spots into v_spots from expeditions
   where id = new.expedition_id and status <> 'cancelled' for update;
  if not found then raise exception 'Expedição não encontrada ou cancelada'; end if;
  if v_spots < new.spots then raise exception 'Vagas insuficientes'; end if;
  update expeditions set available_spots = available_spots - new.spots where id = new.expedition_id;
  return new;
end $$;

create or replace function public.enrollments_release_spots() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if old.status <> 'cancelled' then
    update expeditions set available_spots = least(capacity, available_spots + old.spots)
     where id = old.expedition_id;
  end if;
  return old;
end $$;

drop trigger if exists enrollments_reserve_spots on public.enrollments;
create trigger enrollments_reserve_spots before insert on public.enrollments
  for each row execute function public.enrollments_reserve_spots();

drop trigger if exists enrollments_release_spots on public.enrollments;
create trigger enrollments_release_spots after delete on public.enrollments
  for each row execute function public.enrollments_release_spots();

create or replace function public.enroll_in_expedition(
  p_expedition_id bigint, p_user_id text, p_user_name text, p_user_email text, p_spots integer
) returns jsonb
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or p_user_id is distinct from auth.uid()::text then
    return jsonb_build_object('success', false, 'error', 'Faça login para se inscrever');
  end if;
  if p_spots is null or p_spots < 1 or p_spots > 20 then
    return jsonb_build_object('success', false, 'error', 'Número de vagas inválido');
  end if;
  if exists (select 1 from enrollments where expedition_id = p_expedition_id and user_id = p_user_id) then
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
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or p_user_id is distinct from auth.uid()::text then
    return jsonb_build_object('success', false, 'error', 'Faça login para cancelar');
  end if;
  delete from enrollments where expedition_id = p_expedition_id and user_id = p_user_id;
  if not found then
    return jsonb_build_object('success', false, 'error', 'Inscrição não encontrada');
  end if;
  return jsonb_build_object('success', true, 'error', null);
exception when others then
  return jsonb_build_object('success', false, 'error', sqlerrm);
end $$;

revoke all on function public.enroll_in_expedition(bigint, text, text, text, integer) from public, anon;
revoke all on function public.cancel_enrollment(bigint, text) from public, anon;
grant execute on function public.enroll_in_expedition(bigint, text, text, text, integer) to authenticated;
grant execute on function public.cancel_enrollment(bigint, text) to authenticated;
revoke all on function public.enrollments_reserve_spots() from public, anon, authenticated;
revoke all on function public.enrollments_release_spots() from public, anon, authenticated;

create table if not exists public.guide_pix_keys (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  pix_key_type text not null check (pix_key_type in ('cpf', 'cnpj', 'email', 'phone', 'random')),
  pix_key_value text not null,
  pix_key_status text not null default 'pending' check (pix_key_status in ('pending', 'active', 'inactive')),
  pix_key_verified boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint guide_pix_keys_user_id_unique unique (user_id)
);

alter table public.guide_pix_keys enable row level security;

drop policy if exists "guide can view own pix key" on public.guide_pix_keys;
create policy "guide can view own pix key" on public.guide_pix_keys
  for select to authenticated
  using (auth.uid() = user_id);

drop policy if exists "guide can insert own pix key" on public.guide_pix_keys;
create policy "guide can insert own pix key" on public.guide_pix_keys
  for insert to authenticated
  with check (auth.uid() = user_id and pix_key_status = 'pending' and pix_key_verified = false);

drop policy if exists "guide can update own pix key" on public.guide_pix_keys;
create policy "guide can update own pix key" on public.guide_pix_keys
  for update to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id and pix_key_status = 'pending' and pix_key_verified = false);

commit;
