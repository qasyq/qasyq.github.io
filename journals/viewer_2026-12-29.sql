-- Роль «viewer» (ЦО): видит всё, что админ, но ничего не меняет.
alter table staff drop constraint staff_role_check;
alter table staff add constraint staff_role_check check (role in ('employee','manager','admin','viewer'));

create or replace function public.can_point(p text) returns boolean language sql stable security definer set search_path to 'public' as $f$
  select exists(select 1 from sessions x join staff s on s.id=x.staff_id where x.uid=auth.uid() and s.active and (
    s.role in ('admin','viewer')
    or exists(select 1 from staff_points sp where sp.staff_id=s.id and sp.point_id=p)
    or (s.role='manager' and exists(select 1 from points q where q.id=p and q.city=any(s.cities))))) $f$;

-- запись: только не-наблюдатели
create or replace function public.can_write(p text) returns boolean language sql stable set search_path to 'public' as $f$
  select can_point(p) and coalesce(me_role(),'')<>'viewer' $f$;
grant execute on function public.can_write(text) to authenticated;

drop policy if exists en_ins on entries; create policy en_ins on entries for insert with check (can_write(point_id) and author_id=me_id());
drop policy if exists en_upd on entries; create policy en_upd on entries for update using (can_write(point_id) and (author_id=me_id() or is_boss())) with check (can_write(point_id));
drop policy if exists ph_ins on photos; create policy ph_ins on photos for insert with check (can_write(point_id) and author_id=me_id());
drop policy if exists ph_upd on photos; create policy ph_upd on photos for update using (can_write(point_id)) with check (can_write(point_id));
drop policy if exists ph_obj_ins on storage.objects; create policy ph_obj_ins on storage.objects for insert to authenticated with check (bucket_id='photos' and can_write((storage.foldername(name))[1]));

-- наблюдатель видит список сотрудников и доступы (только чтение)
drop policy if exists s_sel on staff; create policy s_sel on staff for select using (id=me_id() or is_boss() or me_role()='viewer');
drop policy if exists sp_sel on staff_points; create policy sp_sel on staff_points for select using (staff_id=me_id() or (is_boss() and can_point(point_id)) or me_role()='viewer');

-- вход: наблюдатель есть в списке любой точки, как админ
create or replace function public.login_roster(p text) returns table(id uuid, name text, has_pin boolean) language sql stable security definer set search_path to 'public' as $f$
  select s.id, split_part(s.name,' ',1) || coalesce(' ' || nullif(left(split_part(s.name,' ',2),1),'') || '.', ''), s.pin_hash is not null
  from staff s where s.active and (exists(select 1 from staff_points sp where sp.staff_id=s.id and sp.point_id=p)
    or (s.role in ('manager','admin','viewer') and exists(select 1 from points q where q.id=p and (s.role in ('admin','viewer') or q.city=any(s.cities)))))
  order by s.role='employee', s.name $f$;

-- ЦО (из реестра 21.12)
insert into staff(name, role, cities, active) values
 ('Гульфира Абузярова','viewer',array['Алматы'],true),
 ('Гульбахрам Козиева','viewer',array['Алматы'],true),
 ('Ольга Кучина','viewer',array['Алматы'],true),
 ('Юлия Цой','viewer',array['Алматы'],true);
