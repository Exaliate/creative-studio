-- Creative studio: one row per item, private to its owner.
-- Paste into Supabase: SQL Editor -> New query -> Run.

create table if not exists public.items (
  user_id    uuid        not null default auth.uid() references auth.users (id) on delete cascade,
  id         text        not null,
  data       jsonb       not null,
  updated_at timestamptz not null default now(),
  primary key (user_id, id)
);

alter table public.items enable row level security;

drop policy if exists "own items: read"   on public.items;
drop policy if exists "own items: insert" on public.items;
drop policy if exists "own items: update" on public.items;
drop policy if exists "own items: delete" on public.items;
create policy "own items: read"   on public.items for select using (auth.uid() = user_id);
create policy "own items: insert" on public.items for insert with check (auth.uid() = user_id);
create policy "own items: update" on public.items for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "own items: delete" on public.items for delete using (auth.uid() = user_id);

-- Live sync between open tabs and devices.
do $$ begin
  alter publication supabase_realtime add table public.items;
exception when duplicate_object then null; end $$;
