-- KnowBase: skema awal (Fase 2)
-- Tabel inti: profiles, organizations, organization_members, collections, documents,
-- document_chunks, conversations, messages, message_citations.
--
-- Prinsip keamanan:
-- * Semua tabel mengaktifkan Row Level Security (RLS).
-- * Frontend TIDAK membaca tabel langsung: role anon/authenticated tidak diberi akses
--   (kecuali membaca/mengubah profil sendiri).
-- * Backend memakai role khusus `knowbase_api` (bukan superuser) dan menegakkan isolasi
--   organisasi di setiap query.

create extension if not exists vector with schema extensions;
create extension if not exists pgcrypto with schema extensions;

-- ---------------------------------------------------------------------------
-- Role backend
-- ---------------------------------------------------------------------------
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'knowbase_api') then
    -- Password diatur terpisah (ALTER ROLE ... PASSWORD) saat deploy, tidak pernah di-commit.
    create role knowbase_api login noinherit;
  end if;
end
$$;

alter role knowbase_api set search_path = public, extensions;
grant usage on schema public to knowbase_api;
grant usage on schema extensions to knowbase_api;

-- ---------------------------------------------------------------------------
-- Fungsi bantu
-- ---------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- profiles (1-1 dengan auth.users)
-- ---------------------------------------------------------------------------
create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  email text,
  full_name text check (char_length(full_name) <= 120),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger profiles_set_updated_at before update on public.profiles
  for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- organizations & members
-- ---------------------------------------------------------------------------
create table public.organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) between 1 and 120),
  slug text not null unique check (slug ~ '^[a-z0-9][a-z0-9-]{1,62}$'),
  created_by uuid references public.profiles (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger organizations_set_updated_at before update on public.organizations
  for each row execute function public.set_updated_at();

create table public.organization_members (
  organization_id uuid not null references public.organizations (id) on delete cascade,
  user_id uuid not null references public.profiles (id) on delete cascade,
  role text not null check (role in ('owner', 'admin', 'member')),
  created_at timestamptz not null default now(),
  primary key (organization_id, user_id)
);

create index organization_members_user_idx on public.organization_members (user_id);

-- ---------------------------------------------------------------------------
-- collections
-- ---------------------------------------------------------------------------
create table public.collections (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations (id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  description text check (char_length(description) <= 1000),
  created_by uuid references public.profiles (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, name),
  -- dipakai sebagai target foreign key gabungan (mencegah dokumen ditaruh di collection org lain)
  unique (organization_id, id)
);

create trigger collections_set_updated_at before update on public.collections
  for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- documents
-- ---------------------------------------------------------------------------
create table public.documents (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations (id) on delete cascade,
  collection_id uuid not null,
  title text not null check (char_length(title) between 1 and 255),
  original_filename text not null check (char_length(original_filename) between 1 and 255),
  storage_path text not null unique,
  mime_type text not null,
  size_bytes bigint not null check (size_bytes > 0),
  sha256 text not null check (sha256 ~ '^[0-9a-f]{64}$'),
  page_count integer check (page_count >= 0),
  status text not null default 'pending'
    check (status in ('pending', 'processing', 'ready', 'failed')),
  error_message text,
  attempts integer not null default 0,
  locked_at timestamptz,
  uploaded_by uuid references public.profiles (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  processed_at timestamptz,
  unique (organization_id, sha256),
  unique (organization_id, id),
  foreign key (organization_id, collection_id)
    references public.collections (organization_id, id) on delete cascade
);

create index documents_collection_idx on public.documents (collection_id);
create index documents_queue_idx on public.documents (status, created_at)
  where status in ('pending', 'processing');

create trigger documents_set_updated_at before update on public.documents
  for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- document_chunks (+ embedding pgvector)
-- ---------------------------------------------------------------------------
create table public.document_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null,
  organization_id uuid not null,
  collection_id uuid not null,
  chunk_index integer not null check (chunk_index >= 0),
  page_number integer not null check (page_number >= 1),
  content text not null,
  token_count integer not null check (token_count > 0),
  embedding extensions.vector(1536) not null,
  embedding_model text not null,
  created_at timestamptz not null default now(),
  unique (document_id, chunk_index),
  foreign key (organization_id, document_id)
    references public.documents (organization_id, id) on delete cascade
);

create index document_chunks_org_collection_idx
  on public.document_chunks (organization_id, collection_id);
create index document_chunks_embedding_idx
  on public.document_chunks using hnsw (embedding extensions.vector_cosine_ops);

-- ---------------------------------------------------------------------------
-- conversations, messages, citations
-- ---------------------------------------------------------------------------
create table public.conversations (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations (id) on delete cascade,
  user_id uuid not null references public.profiles (id) on delete cascade,
  collection_id uuid references public.collections (id) on delete set null,
  title text not null default 'Percakapan baru' check (char_length(title) <= 200),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (organization_id, id)
);

create index conversations_user_idx on public.conversations (organization_id, user_id, updated_at desc);

create trigger conversations_set_updated_at before update on public.conversations
  for each row execute function public.set_updated_at();

create table public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null,
  organization_id uuid not null,
  role text not null check (role in ('user', 'assistant')),
  content text not null,
  status text not null default 'complete' check (status in ('complete', 'error')),
  model text,
  retrieval_meta jsonb,
  created_at timestamptz not null default now(),
  foreign key (organization_id, conversation_id)
    references public.conversations (organization_id, id) on delete cascade
);

create index messages_conversation_idx on public.messages (conversation_id, created_at);

create table public.message_citations (
  id uuid primary key default gen_random_uuid(),
  message_id uuid not null references public.messages (id) on delete cascade,
  chunk_id uuid references public.document_chunks (id) on delete set null,
  document_id uuid references public.documents (id) on delete set null,
  source_number integer not null check (source_number >= 1),
  document_title text not null,
  page_number integer not null check (page_number >= 1),
  snippet text not null,
  similarity real,
  unique (message_id, source_number)
);

create index message_citations_message_idx on public.message_citations (message_id);
create index message_citations_chunk_idx on public.message_citations (chunk_id);
create index message_citations_document_idx on public.message_citations (document_id);

-- Index untuk foreign key yang belum tercakup (disarankan Supabase advisor)
create index organizations_created_by_idx on public.organizations (created_by);
create index collections_created_by_idx on public.collections (created_by);
create index documents_uploaded_by_idx on public.documents (uploaded_by);
create index document_chunks_doc_idx on public.document_chunks (organization_id, document_id);
create index conversations_collection_idx on public.conversations (collection_id);
create index conversations_user_fk_idx on public.conversations (user_id);
create index messages_org_conversation_idx on public.messages (organization_id, conversation_id);

-- ---------------------------------------------------------------------------
-- Pendaftaran user baru: buat profil + organisasi pribadi + keanggotaan owner
-- ---------------------------------------------------------------------------
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  new_org_id uuid;
  display_name text;
begin
  display_name := nullif(trim(coalesce(new.raw_user_meta_data ->> 'full_name', '')), '');

  insert into public.profiles (id, email, full_name)
  values (new.id, new.email, left(display_name, 120));

  insert into public.organizations (name, slug, created_by)
  values (
    left(coalesce(display_name, split_part(coalesce(new.email, 'Organisasi'), '@', 1)), 100)
      || ' Workspace',
    'org-' || replace(new.id::text, '-', ''),
    new.id
  )
  returning id into new_org_id;

  insert into public.organization_members (organization_id, user_id, role)
  values (new_org_id, new.id, 'owner');

  insert into public.collections (organization_id, name, description, created_by)
  values (new_org_id, 'Umum', 'Collection bawaan untuk dokumen organisasi.', new.id);

  return new;
end;
$$;

revoke all on function public.handle_new_user() from public, anon, authenticated;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- Row Level Security & hak akses
-- ---------------------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.organizations enable row level security;
alter table public.organization_members enable row level security;
alter table public.collections enable row level security;
alter table public.documents enable row level security;
alter table public.document_chunks enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.message_citations enable row level security;

-- Frontend tidak mengakses tabel langsung: cabut semua hak default.
revoke all on all tables in schema public from anon, authenticated;
revoke execute on function public.set_updated_at() from public, anon, authenticated;

-- Pengecualian: user boleh melihat & mengubah profilnya sendiri.
grant select, update (full_name) on public.profiles to authenticated;

create policy "profil sendiri: baca" on public.profiles
  for select to authenticated
  using ((select auth.uid()) = id);

create policy "profil sendiri: ubah" on public.profiles
  for update to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

-- Backend: akses penuh ke tabel aplikasi; isolasi organisasi ditegakkan di service layer.
grant select, insert, update, delete on
  public.profiles,
  public.organizations,
  public.organization_members,
  public.collections,
  public.documents,
  public.document_chunks,
  public.conversations,
  public.messages,
  public.message_citations
to knowbase_api;

do $$
declare
  t text;
begin
  foreach t in array array[
    'profiles', 'organizations', 'organization_members', 'collections', 'documents',
    'document_chunks', 'conversations', 'messages', 'message_citations'
  ] loop
    execute format(
      'create policy "backend api: akses penuh" on public.%I for all to knowbase_api using (true) with check (true)',
      t
    );
  end loop;
end
$$;
