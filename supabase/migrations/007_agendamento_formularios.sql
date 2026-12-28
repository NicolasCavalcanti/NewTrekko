-- 007 · Rotina que reenvia os avisos dos formulários (a cada 15 minutos). RECONSTRUÇÃO: ver o aviso da 006.
-- Um ambiente de homologação precisa trocar o endereço abaixo pelo do próprio projeto.
create extension if not exists pg_cron;
create extension if not exists pg_net;
select cron.unschedule(jobid) from cron.job where jobname = 'trekko-formularios-avisos';
select cron.schedule(
  'trekko-formularios-avisos',
  '*/15 * * * *',
  $$
  select net.http_post(
    url := 'https://nyvfwvydcwmbafzxfozk.supabase.co/functions/v1/formularios/rotina',
    headers := '{"Content-Type": "application/json"}'::jsonb,
    body := '{}'::jsonb,
    timeout_milliseconds := 60000
  );
  $$
);
