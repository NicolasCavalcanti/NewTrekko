-- =============================================================================
-- Trekko — agenda a rotina de pagamentos (migração 005)
-- A cada 10 minutos o banco chama a função "pagamentos/rotina", que:
--   * libera vagas de PIX não pagos no prazo e cancela o PIX no Mercado Pago;
--   * envia reembolsos pedidos (cancelamentos, contestações aceitas, guia que cancelou);
--   * consulta no Mercado Pago os PIX em aberto e os reembolsos em andamento (caso uma notificação se perca);
--   * libera os repasses aos guias depois do prazo de contestação (o Trekko envia o PIX: billing.repasses_a_pagar).
-- A rotina não faz nada fora de hora: chamá-la mais vezes não antecipa repasses.
-- Rodar depois da 004 e depois de publicar a função "pagamentos".
-- =============================================================================
create extension if not exists pg_cron;
create extension if not exists pg_net;

select cron.unschedule(jobid) from cron.job where jobname = 'trekko-pagamentos-rotina';

select cron.schedule(
  'trekko-pagamentos-rotina',
  '*/10 * * * *',
  $$
  select net.http_post(
    url := 'https://nyvfwvydcwmbafzxfozk.supabase.co/functions/v1/pagamentos/rotina',
    headers := '{"Content-Type": "application/json"}'::jsonb,
    body := '{}'::jsonb,
    timeout_milliseconds := 60000
  );
  $$
);

-- Conferir: select jobname, schedule, active from cron.job;
--           select status, return_message, start_time from cron.job_run_details order by start_time desc limit 5;
-- Pausar:   select cron.unschedule('trekko-pagamentos-rotina');
