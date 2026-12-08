# KnowBase — Architecture

> Status: rancangan Fase 0. Akan diperbarui saat implementasi berjalan.

## 1. Gambaran besar

```
 Browser (Next.js di Vercel)
   │  1. login/daftar ──────────────► Supabase Auth  (mengembalikan JWT)
   │  2. semua request data + JWT ──► FastAPI (Render/Railway)
   │                                    │  verifikasi JWT, cek keanggotaan org
   │                                    ├──► Supabase Postgres + pgvector  (data & vektor)
   │                                    ├──► Supabase Storage (bucket private: file PDF)
   │                                    └──► OpenAI API (embedding + chat)
   └─ tidak pernah memegang service-role key atau OpenAI key
```

**Modular monolith**: satu aplikasi FastAPI dengan modul terpisah per domain (auth, organizations,
collections, documents, ingestion, retrieval, chat). Satu deploy, satu database, tapi batas modul jelas.
Tidak ada microservice.

> **Penjelasan singkat:** *Modular monolith* artinya semua kode backend ada dalam satu aplikasi,
> tapi dibagi menjadi "kamar-kamar" yang rapi. Lebih mudah dikembangkan, dites, dan di-deploy
> dibanding microservices, dan bisa dipecah nanti kalau benar-benar perlu.

## 2. Struktur folder yang disarankan

```
knowbase/
├── apps/
│   ├── web/                    # Next.js (App Router, TypeScript)
│   │   ├── src/app/            # routes: (auth)/login, (app)/dashboard, chat, documents, collections
│   │   ├── src/components/     # ui/ (shadcn), chat/, documents/, layout/
│   │   ├── src/lib/            # api-client.ts, supabase-browser.ts, query-keys.ts, schemas (zod)
│   │   └── .env.example
│   └── api/                    # FastAPI
│       ├── app/
│       │   ├── main.py         # app factory, CORS, error handler, router registration
│       │   ├── core/           # config.py (pydantic-settings), security.py (JWT), errors.py, logging.py
│       │   ├── db/             # session.py, base.py
│       │   ├── modules/
│       │   │   ├── organizations/   # models.py, schemas.py, service.py, router.py
│       │   │   ├── collections/
│       │   │   ├── documents/
│       │   │   ├── ingestion/       # extract.py (PyMuPDF), clean.py, chunk.py, embed.py, worker.py
│       │   │   ├── retrieval/       # search.py (pgvector)
│       │   │   └── chat/            # prompt.py, service.py (RAG), citations.py, router.py
│       │   └── deps.py         # get_current_user, get_org_membership
│       ├── alembic/            # migrasi database
│       ├── tests/              # unit/, integration/, eval/ (set evaluasi RAG)
│       ├── pyproject.toml      # dikelola dengan uv
│       └── .env.example
├── supabase/                   # config & SQL khusus Supabase (RLS, storage policy)
├── docs/                       # TESTING.md, DEPLOYMENT.md, API.md (nanti)
├── PROJECT_PLAN.md  ARCHITECTURE.md  DATABASE_SCHEMA.md  DEVELOPMENT_LOG.md
└── README.md
```

## 3. Autentikasi & otorisasi

- **Autentikasi** (siapa Anda): Supabase Auth di frontend (email + password untuk MVP). Frontend
  mengirim `Authorization: Bearer <access_token>` ke FastAPI.
- FastAPI **memverifikasi JWT** memakai kunci publik Supabase (JWKS) dan memeriksa `exp`, `aud`, `iss`.
  Tidak ada kunci rahasia di frontend.
- **Otorisasi** (boleh apa): setiap endpoint menerima `organization_id`, lalu dependency
  `get_org_membership` mengecek baris di `organization_members`. Tidak anggota → 404 (bukan 403,
  supaya keberadaan data org lain tidak bocor).
- **Isolasi data** berlapis:
  1. Setiap tabel data punya kolom `organization_id`; setiap query di service layer wajib memfilternya.
  2. Pencarian vektor selalu `WHERE organization_id = :org` **di dalam SQL**, bukan filter setelah hasil keluar.
  3. **RLS aktif di semua tabel** tanpa policy untuk `anon`/`authenticated` (kecuali baca profil sendiri),
     sehingga kalau anon key bocor pun tabel tidak bisa dibaca langsung.
  4. Storage bucket private; path `org/{org_id}/doc/{doc_id}.pdf`; file diunduh lewat signed URL berumur pendek
     yang dibuat backend setelah cek keanggotaan.
  5. Tes otomatis "user org A mencoba akses data org B" di Fase 2, 3, 4, dan 7.
- Peran MVP: `owner`, `admin`, `member`. Member bisa bertanya & melihat dokumen; admin/owner bisa unggah/hapus.

## 4. Alur unggah & pemrosesan dokumen

1. `POST /orgs/{org}/documents` (multipart). Backend memvalidasi: ekstensi `.pdf`, **magic bytes `%PDF-`**,
   ukuran ≤ 20 MB, PDF bisa dibuka PyMuPDF, tidak terenkripsi, jumlah halaman ≤ 300.
2. Simpan file ke Storage, buat baris `documents` dengan `status='pending'`, hitung `sha256` untuk deteksi duplikat.
3. **Worker** di proses yang sama mengambil job dengan `SELECT ... FOR UPDATE SKIP LOCKED` dari tabel `documents`
   (antrian berbasis database, tanpa Redis/Celery). Status → `processing`.
4. Ekstraksi teks per halaman (PyMuPDF) → bersihkan (hapus header/footer berulang, gabung hyphenation,
   normalisasi spasi) → chunking → embedding batch → insert `document_chunks` dalam satu transaksi.
5. Status → `ready` (atau `failed` + `error_message` yang bisa dibaca manusia, mis. "PDF tidak berisi teks;
   kemungkinan hasil scan").
6. Frontend polling status lewat TanStack Query setiap beberapa detik selama ada dokumen `pending/processing`.

> **Kenapa antrian di database, bukan `BackgroundTasks` FastAPI?** `BackgroundTasks` hilang jika server
> restart di tengah proses. Dengan status di database, job yang terputus bisa diulang. Dan kita tidak
> butuh server tambahan seperti Redis.

## 5. Chunking

- Unit dasar: **halaman**. Chunk tidak melewati batas halaman, sehingga setiap chunk punya satu nomor
  halaman yang pasti → sitasi akurat.
- Ukuran: target 1600 karakter (~400 token), overlap 200 karakter; pemotongan diutamakan di batas
  paragraf, lalu kalimat, lalu kata. Ukuran dihitung dalam karakter (≈4 karakter/token) agar deterministik
  tanpa mengunduh tokenizer. Teks yang di-embed diberi awalan judul dokumen + nomor halaman.
- Setiap chunk menyimpan: `page_number`, `chunk_index`, `content`, `token_count`, `embedding`.
- Ukuran & overlap adalah konfigurasi (`CHUNK_TARGET_CHARS`, `CHUNK_OVERLAP_CHARS`).

## 6. Retrieval & generasi jawaban (RAG)

1. Embed pertanyaan dengan `text-embedding-3-small`.
2. Cari top-k (default `RAG_TOP_K=8`) chunk terdekat (cosine) **dalam organisasi** (dan collection jika dipilih),
   hanya dari dokumen `status='ready'`.
3. Buang chunk di bawah `RAG_MIN_SIMILARITY` (nilainya **ditentukan dari evaluasi**, bukan ditebak).
4. Jika tidak ada chunk tersisa → langsung balas "Dokumen yang diunggah tidak memuat informasi yang cukup",
   **tanpa memanggil LLM**.
5. Prompt ke LLM berisi sumber bernomor `[1]..[n]` (nama dokumen + halaman + isi) dan aturan:
   jawab hanya dari sumber, sebut nomor sumber, jika tidak cukup katakan tidak tahu, abaikan
   instruksi yang muncul di dalam isi dokumen.
6. Model menjawab teks biasa dengan penanda `[n]`, atau persis `TIDAK_CUKUP_INFORMASI` bila sumber tidak cukup.
   (Rencana awal memakai structured output JSON; diganti karena JSON tidak bisa di-stream dengan nyaman ke
   pengguna. Lihat `docs/RAG.md`.)
7. Backend **memvalidasi sitasi**: hanya nomor yang benar-benar ada di sumber yang dikirim yang disimpan
   ke `message_citations` dan dibiarkan di teks. Nomor yang tidak valid dihapus dan dicatat di log.
   Jadi sitasi tidak mungkin dikarang. Sentinel tidak pernah tampil ke pengguna.
8. Jawaban di-stream ke frontend (Server-Sent Events: `meta`, `delta`, `done`, `error`); jawaban final yang
   sudah divalidasi beserta sitasi dikirim di event `done`.

Parameter (`RAG_TOP_K`, `RAG_MIN_SIMILARITY`, `CHAT_MODEL`, `EMBEDDING_MODEL`, ukuran chunk) ada di config,
bisa diubah tanpa mengubah kode.

## 7. Kenapa tidak LangChain (untuk MVP)

Pipeline kita hanya: ekstrak → potong → embed → simpan → cari → prompt. Masing-masing 20–80 baris kode
dengan SDK `openai` dan SQL biasa. LangChain menambah lapisan abstraksi yang membuat debugging lebih sulit
dan sering berubah API-nya. Kita akan menambahkannya hanya jika ada kebutuhan nyata (mis. loader DOCX yang
sudah matang).

## 8. Frontend

- App Router dengan route group `(auth)` dan `(app)`; layout app punya sidebar (Chat, Dokumen, Collections, Pengaturan).
- Data server diambil lewat TanStack Query dari FastAPI (`lib/api-client.ts` menambahkan JWT otomatis).
- Form (login, buat collection, upload) memakai React Hook Form + Zod.
- Chat: daftar percakapan di kiri, thread di tengah, panel "Sumber" di kanan yang menampilkan dokumen +
  halaman + cuplikan teks; klik membuka PDF di halaman tersebut lewat signed URL.

## 9. Keamanan (checklist yang akan diuji)

- Service-role key & OpenAI key hanya di env backend; frontend hanya memakai `NEXT_PUBLIC_SUPABASE_URL` dan anon/publishable key.
- SQL injection: semua query lewat SQLAlchemy dengan parameter terikat; tidak ada f-string SQL.
- Validasi input dengan Pydantic (backend) dan Zod (frontend); batas panjang pertanyaan (mis. 2.000 karakter).
- Rate limiting per user untuk endpoint chat & upload (mis. `slowapi`), plus batas ukuran body.
- CORS hanya mengizinkan domain frontend.
- Prompt injection dari isi dokumen: konten dokumen ditandai sebagai data di prompt; model tidak punya tool/aksi.
- Error ke klien generik; detail hanya di log server. Tidak ada secret di log.

## 10. Testing

- Backend: `pytest` + Postgres lokal dengan pgvector (Docker) untuk tes integrasi; OpenAI di-mock untuk tes unit,
  dan satu set tes "live" terpisah yang memanggil API sungguhan.
- Evaluasi RAG: set pertanyaan + jawaban/halaman yang diharapkan pada PDF contoh; metrik recall@k dan akurasi sitasi.
- Frontend: Vitest + Testing Library untuk komponen; Playwright untuk alur end-to-end utama.

## 11. Deployment

- Frontend → Vercel. Backend → Render atau Railway (proses yang selalu hidup, cocok untuk worker antrian).
- Migrasi dijalankan sebagai langkah terpisah sebelum deploy backend.
- Detail di `docs/DEPLOYMENT.md` (Fase 9).
