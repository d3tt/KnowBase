-- supabase-only: tabel storage.buckets hanya ada di Supabase (lokal memakai penyimpanan file).
-- Bucket private untuk file dokumen. Tidak ada policy untuk anon/authenticated:
-- hanya backend (secret key) yang bisa membaca/menulis; user mengunduh lewat signed URL.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('documents', 'documents', false, 20971520, array['application/pdf'])
on conflict (id) do update
  set public = false,
      file_size_limit = excluded.file_size_limit,
      allowed_mime_types = excluded.allowed_mime_types;
