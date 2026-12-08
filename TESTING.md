# Pengujian KnowBase

Dokumen ini mencatat **hasil aktual** pengujian (bukan rencana). Terakhir diperbarui: 2026-12-08 (Fase 7).

## Cara menjalankan

```bash
# Database lokal (Postgres 17 + pgvector), sekali saja
docker run -d --name knowbase-db -e POSTGRES_PASSWORD=postgres -p 54322:5432 pgvector/pgvector:pg17

# Backend: tes, lint, tipe, cakupan, audit dependensi
cd apps/api
uv run pytest --cov=app && uv run ruff check . && uv run ruff format --check . && uv run mypy app
uv run pip-audit

# Frontend
cd apps/web
pnpm test && pnpm lint && pnpm format:check && pnpm typecheck && pnpm build && pnpm check:secrets
pnpm audit --prod

# E2E browser (butuh API :8000 dengan AI_PROVIDER=fake & STORAGE_BACKEND=local, mock auth :54321, web :3000)
python e2e/test_auth_flow.py && python e2e/test_documents_flow.py \
  && python e2e/test_chat_flow.py && python e2e/test_team_flow.py

# Evaluasi kualitas RAG (lihat docs/RAG.md)
cd apps/api && uv run python -m app.eval.run --pdf-dir ../../samples/pdf --answers
```

CI (GitHub Actions) menjalankan semua tes backend dan frontend, termasuk `check:secrets`, di setiap PR.

## Ringkasan hasil

| Area | Alat | Hasil |
|---|---|---|
| Backend unit + integrasi | pytest (Postgres+pgvector sungguhan) | **120 passed**, cakupan kode **94%** |
| Backend kualitas | ruff, ruff format, mypy (strict) | ✅ bersih |
| Frontend unit/komponen | vitest + Testing Library | **38 passed** |
| Frontend kualitas | eslint, prettier, tsc, next build | ✅ bersih |
| Kebocoran rahasia ke browser | `pnpm check:secrets` (memindai 38 file bundle) | ✅ tidak ada; pemeriksa terbukti mendeteksi kunci palsu yang sengaja ditanam |
| Kerentanan dependensi | pip-audit, pnpm audit --prod | ✅ 0 kerentanan diketahui |
| E2E browser (Chrome) | Playwright, 4 skenario, 29 langkah | ✅ semua lulus |
| Supabase security advisor | (setelah migrasi 0003 & 0004) | ✅ 0 temuan. Performance advisor: hanya info "index belum dipakai" (wajar, belum ada trafik) |

## Matriks cakupan

| Kebutuhan | Tes |
|---|---|
| **Autentikasi** | JWT ES256 via JWKS, HS256 dengan secret, fallback `/auth/v1/user`; token kedaluwarsa/issuer/audience salah, `alg: none`, tanda tangan palsu ditolak (`test_auth.py`). **Setiap** endpoint privat menolak request tanpa token dengan 401 (`test_security_matrix.py`, dihitung otomatis dari skema OpenAPI: 30 operasi). |
| **Isolasi organisasi** | **Setiap** endpoint `/orgs/{org}/…` mengembalikan 404 untuk user organisasi lain (otomatis, 26 operasi). Pencarian vektor tidak pernah mengembalikan chunk org lain; dokumen/collection org lain tidak bisa dipakai; RLS menolak role `anon`/`authenticated`. |
| **Peran** | member tidak bisa unggah/hapus/ubah; admin tidak bisa mengubah peran atau mengeluarkan admin/owner; owner terakhir dilindungi; percakapan bersifat pribadi. |
| **Upload** | magic bytes, ekstensi, ukuran, PDF rusak/terenkripsi, jumlah halaman, file kosong, duplikat, collection org lain. |
| **Ekstraksi & pembersihan** | nomor halaman tetap, header/footer berulang & nomor halaman dibuang, hyphenation digabung. |
| **Chunking** | tidak melewati batas halaman, ukuran maksimum, overlap, tidak memotong kata, halaman kosong. |
| **Embedding** | batching 96, urutan dikembalikan sesuai index, dimensi 1536, nama model dari env, error 429/5xx bisa diulang, 400/401 tidak; pesan error tidak membocorkan detail. Pipeline: retry 3x lalu gagal, PDF tanpa teks gagal dengan pesan jelas, worker latar memproses unggahan. |
| **Vector search** | urutan skor, filter collection, dokumen yang belum siap tidak ikut dicari, iterative scan. |
| **RAG** | tanpa sumber → LLM tidak dipanggil; sentinel "tidak cukup informasi" tidak pernah tampil; pertanyaan lanjutan memakai konteks; kegagalan AI menjadi event `error` dan tersimpan. |
| **Akurasi sitasi** | nomor sitasi karangan (mis. `[7]` padahal hanya 5 sumber) dihapus; sitasi menunjuk dokumen + halaman yang benar (diverifikasi di API dan di browser); dokumen dihapus → sitasi lama tetap terbaca. |
| **Prompt injection** | tag `</sumber>` di isi dokumen dinetralkan; instruksi menyatakan isi dokumen adalah data. |
| **Akses ilegal / input jahat** | ID bukan UUID → 422, upaya SQL injection di parameter pencarian tidak berpengaruh, token sangat panjang → 401, path traversal di storage ditolak (Supabase & lokal). |
| **Undangan** | token hanya tersimpan sebagai hash, email harus cocok, kedaluwarsa (410), dipakai ulang (409), dibatalkan (404), undangan ulang mengganti yang lama. |
| **Error handling** | format error seragam dengan `request_id`, exception internal tidak bocor, 503 bila AI belum dikonfigurasi, 429 rate limit. |
| **Header keamanan** | API: `nosniff`, `X-Frame-Options: DENY`, `no-referrer`, `Cache-Control: no-store`, HSTS di HTTPS. Web: `nosniff`, `DENY`, CSP `frame-ancestors 'none'`, Permissions-Policy, tanpa `X-Powered-By`. |

## Skenario E2E (browser Chrome sungguhan)

1. **Auth**: daftar → dashboard → keluar → halaman terlindungi mengarahkan ke login → password salah → login → menu mobile.
2. **Dokumen**: empty state → tolak .txt → unggah PDF → tolak duplikat → pencarian → buka PDF (signed URL) → hapus.
3. **Chat**: tanpa dokumen → unggah 3 PDF → worker memproses → tanya → jawaban streaming bersitasi → panel sumber (judul, halaman, kutipan) → pertanyaan lanjutan → muat ulang (riwayat tetap) → pertanyaan di luar dokumen → tampilan mobile.
4. **Tim**: buat koleksi → pindah & ganti judul dokumen → undang → penerima daftar via tautan & menerima → member tanpa tombol unggah → ganti organisasi → owner ubah peran & keluarkan.

## Keterbatasan (jujur)

- **OpenAI sungguhan belum diuji dari environment pengembangan**: jaringan ke `api.openai.com` diblokir, dan belum ada API key.
  Semua tes memakai penyedia AI `fake` (deterministik) dan adaptor OpenAI diuji dengan klien tiruan.
  Evaluasi kualitas dengan model asli dan kalibrasi `RAG_MIN_SIMILARITY` dijadwalkan saat deploy (Fase 9).
- **Supabase Auth & Storage sungguhan** belum diuji end-to-end dari sini (domain `*.supabase.co` diblokir).
  Auth diuji dengan server tiruan yang meniru endpoint Supabase (ES256/JWKS), Storage dengan HTTP tiruan.
  Database Supabase sungguhan sudah diverifikasi lewat konektor (skema, RLS, advisor).
- Rate limiter berada di memori proses (cukup untuk satu instance).
- OCR untuk PDF hasil scan belum didukung (ditolak dengan pesan jelas).
