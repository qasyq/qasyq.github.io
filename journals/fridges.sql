-- Холодильное оборудование: список по точкам и цехам (пока замеры вручную, позже — датчики)
create table if not exists fridges(
  id uuid primary key default gen_random_uuid(),
  point_id text not null references points on delete cascade,
  workshop text not null, name text not null,
  kind text not null default 'fridge' check (kind in ('fridge','chamber','freezer')),
  tmin numeric, tmax numeric, sort int not null default 0,
  sensor text,                                   -- на будущее: id датчика
  active_from date not null default ((now() at time zone 'Asia/Almaty')::date), retired_on date,
  created_at timestamptz not null default now());
create index if not exists fridges_p on fridges(point_id);
alter table fridges enable row level security;
drop policy if exists f_sel on fridges; create policy f_sel on fridges for select using (can_point(point_id));
drop policy if exists f_adm on fridges; create policy f_adm on fridges for all using (is_boss() and can_point(point_id)) with check (is_boss() and can_point(point_id));
grant select, insert, update, delete on fridges to anon, authenticated;

-- стартовый список: ДК — 6 холодильников; хаб — по 4 в каждом цехе, на складе 2 камеры
insert into fridges(point_id, workshop, name, kind, tmin, tmax, sort, active_from)
select p.id, w, 'Холодильник '||n, 'fridge', 2, 6, n, '2026-12-01'
from points p, unnest(p.workshops) w, generate_series(1, case when p.hub then 4 else 6 end) n
where w <> 'warehouse' and not exists(select 1 from fridges f where f.point_id=p.id);
insert into fridges(point_id, workshop, name, kind, tmin, tmax, sort, active_from)
select p.id, 'warehouse', x.name, x.kind, x.tmin, x.tmax, x.s, '2026-12-01'
from points p, (values ('Холодильная камера','chamber',2::numeric,6::numeric,1),('Морозильная камера','freezer',null,-18,2)) x(name,kind,tmin,tmax,s)
where 'warehouse' = any(p.workshops) and not exists(select 1 from fridges f where f.point_id=p.id and f.workshop='warehouse');
select p.name, count(f.*) from points p left join fridges f on f.point_id=p.id group by p.name, p.sort order by p.sort;
