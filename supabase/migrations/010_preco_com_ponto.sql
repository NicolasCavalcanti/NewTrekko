-- 010 · "1.350" é mil trezentos e cinquenta
-- O preço da expedição é texto livre. Ponto seguido de grupos de três algarismos é milhar, com ou sem vírgula.
-- Mesma regra de valorDoPreco, em src/lib/formato.ts: o que a página mostra é o que o Pix cobra.
create or replace function billing.price_value(p text) returns numeric language plpgsql immutable as $$
declare t text;
begin
  if p is null then return null; end if;
  t := regexp_replace(p, '[^0-9,.]', '', 'g');
  if t = '' then return null; end if;
  if position(',' in t) > 0 then t := replace(replace(t, '.', ''), ',', '.');
  elsif t ~ '^\d{1,3}(\.\d{3})+$' then t := replace(t, '.', ''); end if;
  return round(t::numeric, 2);
exception when others then return null;
end $$;
