-- Dados parecidos com os de produção, para aplicar a 004 por cima
insert into auth.users (id, email, raw_user_meta_data) values
 ('aaaaaaaa-0000-0000-0000-000000000001', 'guia@example.com',  '{"name":"Gabriel Guia","userType":"guide"}'),
 ('bbbbbbbb-0000-0000-0000-000000000002', 'ana@example.com',   '{"name":"Ana Viajante","userType":"trekker"}'),
 ('cccccccc-0000-0000-0000-000000000003', 'bia@example.com',   '{"name":"Bia Viajante","userType":"trekker"}')
on conflict do nothing;
-- id 1 apagado, id 2 = "Inaugural" (25/04/2026, ainda active), id 3 = paga com inscrição confirmada sem pagamento (o bug)
insert into public.expeditions (id, guide_id, guide_name, trail_id, trail_name, title, start_date, capacity, available_spots, price, status)
values (2, 'aaaaaaaa-0000-0000-0000-000000000001', 'Gabriel Guia', 10, 'Pico do Itacolomi', 'Inaugural', '2026-04-25T00:00:00Z', 10, 10, null, 'active'),
       (3, 'aaaaaaaa-0000-0000-0000-000000000001', 'Gabriel Guia', 11, 'Serra Fina', 'Travessia antiga', '2026-05-10T00:00:00Z', 8, 8, '350', 'active')
on conflict do nothing;
select setval('expeditions_id_seq', 10);
insert into public.enrollments (expedition_id, user_id, user_name, user_email, spots, status)
values (2, 'bbbbbbbb-0000-0000-0000-000000000002', 'Ana Viajante', 'ana@example.com', 1, 'confirmed'),
       (3, 'cccccccc-0000-0000-0000-000000000003', 'Bia Viajante', 'bia@example.com', 2, 'confirmed');
insert into public.guide_pix_keys (user_id, pix_key_type, pix_key_value) values ('aaaaaaaa-0000-0000-0000-000000000001', 'email', 'Guia@Example.com');
