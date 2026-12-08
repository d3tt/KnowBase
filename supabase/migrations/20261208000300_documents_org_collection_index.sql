-- Index untuk foreign key gabungan documents(organization_id, collection_id) (saran Supabase advisor).
create index if not exists documents_org_collection_idx on public.documents (organization_id, collection_id);
