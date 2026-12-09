-- 使っているお店の数（数だけ。お店の名前などは返さない）。GitHub Actions の usage.yml が毎朝読む
-- exclude：数えないお店の id（自分のお店など）
create or replace function public.usage_counts(exclude uuid[] default '{}')
returns jsonb
language sql
security definer
set search_path = public, auth
as $$
  with s as (
    select st.salon_id,
      coalesce(se.refreshed_at, se.updated_at, se.created_at) as at,
      case
        when se.user_agent ilike '%iphone%' or se.user_agent ilike '%ipad%' then
          case when se.user_agent ilike '%safari/%' then 'web_phone' else 'ios_app' end
        when se.user_agent ilike '%android%' then
          case when se.user_agent ilike '%; wv)%' then 'android_app' else 'web_phone' end
        when se.user_agent ilike '%windows%' or se.user_agent ilike '%macintosh%'
          or se.user_agent ilike '%linux%' or se.user_agent ilike '%cros%' then 'pc'
        else 'other' end as kind
    from auth.sessions se
    join public.staff st on st.user_id = se.user_id
    where not (st.salon_id = any(exclude))
  ), w as (
    select d, interval_ from (values ('1d', interval '1 day'), ('7d', interval '7 days'), ('30d', interval '30 days')) v(d, interval_)
  )
  select jsonb_build_object(
    'salons', (select count(*) from public.salons where not (id = any(exclude))),
    'new_1d', (select count(*) from public.salons where not (id = any(exclude)) and created_at > now() - interval '1 day'),
    'active', (select jsonb_object_agg(w.d, jsonb_build_object(
        'all', (select count(distinct salon_id) from s where at > now() - w.interval_),
        'by', coalesce((select jsonb_object_agg(kind, n) from (
                 select kind, count(distinct salon_id) n from s where at > now() - w.interval_ group by kind) k), '{}'::jsonb)))
      from w)
  );
$$;
revoke all on function public.usage_counts(uuid[]) from public;
grant execute on function public.usage_counts(uuid[]) to anon, authenticated;
