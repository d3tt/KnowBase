-- Undangan anggota organisasi.
-- Token undangan hanya disimpan sebagai hash SHA-256: kebocoran database tidak membocorkan tautan
-- undangan yang masih berlaku. Tautan asli hanya ditampilkan sekali kepada admin yang membuatnya.

create table public.organization_invitations (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations (id) on delete cascade,
  email text not null check (email = lower(email) and char_length(email) between 3 and 320),
  role text not null check (role in ('admin', 'member')),
  token_hash text not null unique check (token_hash ~ '^[0-9a-f]{64}$'),
  invited_by uuid references public.profiles (id) on delete set null,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null,
  accepted_at timestamptz,
  accepted_by uuid references public.profiles (id) on delete set null
);

-- Satu undangan aktif per email per organisasi.
create unique index organization_invitations_pending_idx
  on public.organization_invitations (organization_id, email)
  where accepted_at is null;
create index organization_invitations_invited_by_idx on public.organization_invitations (invited_by);
create index organization_invitations_accepted_by_idx on public.organization_invitations (accepted_by);

alter table public.organization_invitations enable row level security;
revoke all on public.organization_invitations from anon, authenticated;
grant select, insert, update, delete on public.organization_invitations to knowbase_api;
create policy "backend api: akses penuh" on public.organization_invitations
  for all to knowbase_api using (true) with check (true);
