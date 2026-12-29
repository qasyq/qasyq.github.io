-- Аккаунты админов и наблюдателей ЦО меняет только администратор.
create or replace function public.staff_role_of(sid uuid) returns text language sql stable security definer set search_path to 'public' as $f$
  select role from staff where id=sid $f$;
grant execute on function public.staff_role_of(uuid) to authenticated;

drop policy if exists s_adm on staff; create policy s_adm on staff for all
  using (is_boss() and (me_role()='admin' or role not in ('admin','viewer')))
  with check (is_boss() and (me_role()='admin' or role not in ('admin','viewer')));

drop policy if exists sp_adm on staff_points; create policy sp_adm on staff_points for all
  using (is_boss() and can_point(point_id) and (me_role()='admin' or coalesce(staff_role_of(staff_id),'') not in ('admin','viewer')))
  with check (is_boss() and can_point(point_id) and (me_role()='admin' or coalesce(staff_role_of(staff_id),'') not in ('admin','viewer')));
