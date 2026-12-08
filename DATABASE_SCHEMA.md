# KnowBase — Database Schema

> Status: **diterapkan di Supabase (Fase 2)**. SQL sumber: `supabase/migrations/`. Dites di Postgres 17 + pgvector lokal dan CI.
> Database: Supabase Postgres, ekstensi `vector` (pgvector), `pgcrypto` untuk `gen_random_uuid()`.

## 1. Diagram relasi

```
auth.users (Supabase) 1──1 profiles
profiles 1──* organization_members *──1 organizations
organizations 1──* collections 1──* documents 1──* document_chunks
organizations 1──* conversations 1──* messages 1──* message_citations *──1 document_chunks
```

Prinsip:
- Semua tabel data punya `organization_id` (didenormalisasi ke `document_chunks`, `messages`) supaya
  setiap query bisa difilter per organisasi tanpa join panjang, dan index bisa dipakai.
- Primary key `uuid`. Waktu `timestamptz` dengan default `now()`.
- Penghapusan dokumen menghapus chunk-nya (`ON DELETE CASCADE`). Sitasi lama tetap ada tapi
  `chunk_id` menjadi `NULL`; nama dokumen & halaman disalin ke sitasi supaya riwayat chat tetap terbaca.
- RLS aktif di semua tabel (lihat §4).

## 2. Tabel

### profiles
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | = `auth.users.id`, `ON DELETE CASCADE` |
| full_name | text | |
| created_at | timestamptz | |

Dibuat otomatis oleh trigger saat user mendaftar di Supabase Auth.

### organizations
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | |
| name | text not null | 1–120 karakter |
| slug | text unique not null | |
| created_by | uuid → profiles.id | |
| created_at | timestamptz | |

### organization_members
| kolom | tipe | catatan |
|---|---|---|
| organization_id | uuid → organizations.id cascade | PK gabungan |
| user_id | uuid → profiles.id cascade | PK gabungan |
| role | text check in (`owner`,`admin`,`member`) | |
| created_at | timestamptz | |

### collections
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid → organizations.id cascade | index |
| name | text not null | unique per org |
| description | text | |
| created_by | uuid → profiles.id | |
| created_at, updated_at | timestamptz | |

### documents
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid → organizations.id cascade | index |
| collection_id | uuid → collections.id cascade | index |
| title | text not null | default: nama file |
| original_filename | text not null | |
| storage_path | text not null unique | `org/{org_id}/doc/{id}.pdf` |
| mime_type | text not null | `application/pdf` di MVP |
| size_bytes | bigint not null | ≤ 20 MB |
| sha256 | text not null | deteksi duplikat per org (unique `(organization_id, sha256)`) |
| page_count | int | diisi saat diproses |
| status | text check in (`pending`,`processing`,`ready`,`failed`) | index `(status, created_at)` untuk antrian |
| error_message | text | pesan yang aman ditampilkan |
| attempts | int default 0 | untuk retry worker |
| uploaded_by | uuid → profiles.id | |
| created_at, updated_at, processed_at | timestamptz | |

### document_chunks
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | |
| document_id | uuid → documents.id cascade | index |
| organization_id | uuid | index; disalin dari dokumen |
| collection_id | uuid | disalin; untuk filter per collection |
| chunk_index | int | urutan dalam dokumen |
| page_number | int not null | 1-based, untuk sitasi |
| content | text not null | |
| token_count | int not null | |
| embedding | vector(1536) not null | `text-embedding-3-small` (dimensi default 1536; diverifikasi di Fase 4) |
| embedding_model | text not null | supaya bisa re-embed jika model berganti |
| created_at | timestamptz | |

Index vektor: `HNSW (embedding vector_cosine_ops)`. Karena pencarian selalu difilter per organisasi,
kita akan mengaktifkan iterative scan pgvector (`SET hnsw.iterative_scan = relaxed_order`) dan mengujinya;
untuk data kecil per organisasi, exact search juga cukup cepat. Keputusan final setelah pengukuran di Fase 4.

### conversations
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | |
| organization_id | uuid → organizations.id cascade | |
| user_id | uuid → profiles.id cascade | percakapan bersifat pribadi milik user |
| collection_id | uuid → collections.id set null | opsional: batasi pencarian ke satu collection |
| title | text | diambil dari pertanyaan pertama |
| created_at, updated_at | timestamptz | index `(user_id, updated_at desc)` |

### messages
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | |
| conversation_id | uuid → conversations.id cascade | index |
| organization_id | uuid | |
| role | text check in (`user`,`assistant`) | |
| content | text not null | |
| status | text check in (`complete`,`error`) | |
| model | text | model chat yang dipakai (assistant) |
| retrieval_meta | jsonb | top_k, threshold, skor, latensi, token usage (untuk evaluasi) |
| created_at | timestamptz | |

### message_citations
| kolom | tipe | catatan |
|---|---|---|
| id | uuid PK | |
| message_id | uuid → messages.id cascade | index |
| chunk_id | uuid → document_chunks.id set null | |
| document_id | uuid → documents.id set null | |
| source_number | int | nomor `[n]` dalam jawaban |
| document_title | text not null | salinan, untuk riwayat |
| page_number | int not null | |
| snippet | text not null | potongan teks yang dikutip |
| similarity | real | skor retrieval |

## 3. Query pencarian (rancangan)

```sql
SELECT c.id, c.document_id, d.title, c.page_number, c.content,
       1 - (c.embedding <=> :query_embedding) AS similarity
FROM document_chunks c
JOIN documents d ON d.id = c.document_id
WHERE c.organization_id = :org_id
  AND (:collection_id IS NULL OR c.collection_id = :collection_id)
  AND d.status = 'ready'
ORDER BY c.embedding <=> :query_embedding
LIMIT :top_k;
```
Semua nilai dikirim sebagai parameter terikat (aman dari SQL injection).

## 4. Row Level Security

Catatan implementasi Fase 2: backend terhubung sebagai role `knowbase_api` (LOGIN, bukan superuser) yang memiliki
policy `for all using (true)` di tabel aplikasi; password role diatur saat deploy dan tidak pernah di-commit.
Kolom tambahan dibanding rancangan: `profiles.email`, `documents.locked_at`, foreign key gabungan `(organization_id, id)`.


- `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` di semua tabel publik.
- Frontend **tidak** membaca tabel langsung; semua lewat FastAPI. Karena itu tidak ada policy untuk role
  `anon`/`authenticated` (default: ditolak), kecuali `profiles`: user boleh `SELECT`/`UPDATE` baris miliknya.
- Backend terhubung sebagai role database server-side; isolasi organisasi ditegakkan di service layer
  dan dibuktikan dengan tes.
- Storage bucket `documents`: private, tanpa policy publik; akses hanya via backend & signed URL.

## 5. Tabel yang sengaja belum dibuat
`invitations` (Fase 6), `audit_logs`, `usage/billing`, `document_categories` (Fase 6 — mungkin cukup kolom
`category` di `documents`). Ditambahkan hanya jika kebutuhan muncul.
