-- 009 · O guia altera a própria expedição
-- A regra estava na 001, mas não existe em produção (conferido em 28/12/2026): lá o banco ignora a alteração em
-- silêncio, e o site antigo contornava apagando e criando a expedição de novo. O gatilho expeditions_guard_update
-- (004) continua impedindo trocar o guia, reduzir vagas já reservadas e mudar a data de expedição com reserva paga.
drop policy if exists "Guides can update own expeditions" on public.expeditions;
create policy "Guides can update own expeditions" on public.expeditions
  for update to authenticated
  using (auth.uid()::text = guide_id)
  with check (auth.uid()::text = guide_id);
