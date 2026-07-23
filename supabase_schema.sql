-- Onceki denemeden kalmis olabilecek tablolari temizle (henuz veri olmadigi icin guvenli)
drop table if exists kur_gunluk cascade;
drop table if exists gosterge_aylik cascade;

-- Günlük döviz kurları (evds_verileri.xlsx "Kur (Günlük)" sheet'ine karşılık gelir)
create table kur_gunluk (
    tarih date primary key,
    usd_alis numeric,
    usd_satis numeric,
    eur_alis numeric,
    eur_satis numeric
);

-- Aylık göstergeler (evds_verileri.xlsx "Altın ve Enflasyon (Aylık)" sheet'ine karşılık gelir)
create table gosterge_aylik (
    donem text primary key,
    altin numeric,
    tufe numeric,
    ito numeric
);

-- Panel (tarayıcı, anon key) sadece OKUYABİLSİN, yazamasın
create policy "anon_read_kur_gunluk"
on kur_gunluk for select
to anon
using (true);

create policy "anon_read_gosterge_aylik"
on gosterge_aylik for select
to anon
using (true);

-- "Automatically expose new tables" kapali oldugu icin temel erisim izinlerini
-- (GRANT) elle vermemiz gerekiyor - RLS politikalari bu izin olmadan devreye girmez
grant select, insert, update on public.kur_gunluk to service_role;
grant select, insert, update on public.gosterge_aylik to service_role;
grant select on public.kur_gunluk to anon;
grant select on public.gosterge_aylik to anon;
