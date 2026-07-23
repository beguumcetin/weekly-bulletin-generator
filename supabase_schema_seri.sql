-- Serbest/ozel EVDS seri sorgulamasi icin esnek tablo
-- Hangi seri kodu girilirse girilsin (USD, altin, faiz, vb.) ayni tabloya yazilir
create table evds_seri_verileri (
    seri_kodu text not null,
    tarih text not null,
    deger numeric,
    primary key (seri_kodu, tarih)
);

create policy "anon_read_evds_seri_verileri"
on evds_seri_verileri for select
to anon
using (true);

grant select, insert, update on public.evds_seri_verileri to service_role;
grant select on public.evds_seri_verileri to anon;
