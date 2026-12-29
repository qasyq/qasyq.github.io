-- ЦО видят «Санитарное состояние» (только просмотр; san_set их не пускает по роли).
alter function public.san_me() rename to san_me_owner;
create function public.san_me() returns boolean language sql stable security definer set search_path to 'public' as $f$
  select coalesce(san_me_owner(),false) or coalesce(me_role(),'')='viewer' $f$;
grant execute on function public.san_me() to authenticated;
drop policy if exists san_s_sel on san_status; create policy san_s_sel on san_status for select using (san_me());
drop policy if exists san_l_sel on san_log; create policy san_l_sel on san_log for select using (san_me());
