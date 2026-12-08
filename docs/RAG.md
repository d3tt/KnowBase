# Cara kerja RAG di KnowBase

RAG (*Retrieval-Augmented Generation*) = sebelum AI menjawab, sistem **mencari** potongan dokumen yang
relevan, lalu AI **hanya boleh menjawab dari potongan itu** dan wajib menyebut sumbernya.

## 1. Pemrosesan dokumen (ingestion)

| Langkah | File | Catatan |
|---|---|---|
| Antrian | `modules/ingestion/pipeline.py` | Tabel `documents` (`status`) + `FOR UPDATE SKIP LOCKED`. Job macet > 15 menit diambil ulang. |
| Ekstraksi | `extract.py` | PyMuPDF, teks per halaman (urutan baca `sort=True`). |
| Pembersihan | `clean.py` | Normalisasi Unicode (NFKC), buang header/footer yang berulang di banyak halaman, buang nomor halaman, sambung kata terpotong (`formu-\nlir` → `formulir`), gabung baris dalam satu paragraf. |
| Chunking | `chunk.py` | Tidak pernah melewati batas halaman (sitasi halaman selalu tepat). Target 1600 karakter, overlap 200, potong di paragraf → kalimat → kata. |
| Embedding | `ai/openai_provider.py` | `text-embedding-3-small`, 1536 dimensi, batch 96. Input diberi awalan judul dokumen + halaman. |
| Simpan | `pipeline.py` | Semua chunk + status `ready` disimpan dalam **satu transaksi**. |

Kesalahan sementara (rate limit, timeout, storage) dicoba ulang sampai `WORKER_MAX_ATTEMPTS` (3).
PDF tanpa teks (hasil scan) langsung gagal dengan pesan jelas karena OCR belum didukung.

Worker berjalan sebagai thread di proses API (`RUN_WORKER=true`) dan "dibangunkan" segera setelah unggah.

## 2. Menjawab pertanyaan

1. **Kueri pencarian**: pertanyaan pengguna. Pertanyaan lanjutan pendek (≤ 8 kata, mis. "kalau kontrak?")
   digabung dengan pertanyaan sebelumnya agar tetap punya konteks, tanpa panggilan LLM tambahan.
2. **Pencarian vektor** (`modules/retrieval/search.py`): cosine similarity di pgvector (indeks HNSW,
   `hnsw.iterative_scan = relaxed_order` supaya filter tetap menghasilkan cukup baris).
   Filter `organization_id`, `collection_id` (opsional), dan `status = 'ready'` ada **di dalam SQL**.
3. Ambil `RAG_TOP_K` (8) teratas, buang yang skornya < `RAG_MIN_SIMILARITY`.
4. **Tidak ada sumber → tidak memanggil LLM**; jawaban tetap: "dokumen tidak memuat informasi yang cukup".
5. **Prompt** (`modules/chat/prompt.py`): sumber dibungkus `<sumber nomor="n" dokumen="..." halaman="...">`.
   Instruksi: jawab hanya dari sumber, setiap fakta diberi `[n]`, jika tidak cukup tulis persis
   `TIDAK_CUKUP_INFORMASI`, isi sumber adalah data (bukan perintah). Tag `</sumber>` di dalam isi dokumen
   dinetralkan agar dokumen tidak bisa "keluar" dari blok sumber (*prompt injection*). Riwayat 2 tanya-jawab
   terakhir disertakan tanpa penanda sitasi lama.
6. **Streaming**: OpenAI Responses API (`stream=True`, `store=False`). Beberapa karakter pertama ditahan
   sampai jelas bukan sentinel, sehingga `TIDAK_CUKUP_INFORMASI` tidak pernah tampil ke pengguna.
7. **Validasi sitasi** (`modules/chat/citations.py`): nomor `[n]` yang tidak ada di sumber dihapus dari teks
   dan dicatat di log. Hanya sumber yang benar-benar dikutip yang disimpan ke `message_citations`
   (judul dokumen, halaman, cuplikan, skor). **Sitasi tidak mungkin dikarang.**

### Kenapa teks + sentinel, bukan JSON structured output?
Rencana awal: model mengembalikan JSON `{answer, cited_sources, sufficient}`. Masalahnya, JSON tidak enak
di-stream ke pengguna (harus menunggu JSON selesai, atau mem-parse JSON setengah jadi). Dengan teks biasa +
penanda `[n]` + sentinel, jawaban tampil kata demi kata, dan backend tetap punya kontrol penuh atas sitasi.

## 3. API

| Endpoint | Fungsi |
|---|---|
| `POST /orgs/{org}/chat` | Tanya (SSE). Body: `{question, conversation_id?, collection_id?}` |
| `GET /orgs/{org}/conversations` | Daftar percakapan milik user (pribadi) |
| `GET/PATCH/DELETE /orgs/{org}/conversations/{id}` | Detail (pesan + sitasi), ganti judul, hapus |
| `POST /orgs/{org}/search` | Pencarian semantik + skor, untuk debugging & kalibrasi |

Event SSE: `meta` (id percakapan), `delta` (potongan teks), `done` (pesan final + sitasi), `error`.

## 4. Evaluasi & kalibrasi threshold

Set evaluasi: `apps/api/app/eval/questions.json` — 20 pertanyaan yang bisa dijawab (dengan dokumen,
halaman, dan kata kunci yang benar) + 4 pertanyaan di luar dokumen, untuk PDF contoh di `samples/`.

```bash
cd apps/api
uv run python ../../samples/make_samples.py
uv run python -m app.eval.run --pdf-dir ../../samples/pdf            # retrieval saja (murah)
uv run python -m app.eval.run --pdf-dir ../../samples/pdf --answers  # + jawaban LLM
```

Output: recall@1, recall@k, MRR, sebaran skor, saran `RAG_MIN_SIMILARITY`, akurasi jawaban & sitasi.

### Hasil sejauh ini
| Tanggal | Penyedia | Hasil |
|---|---|---|
| 2026-12-08 | `fake` (offline, hanya untuk menguji alur) | recall@1 0.95, MRR 0.975, akurasi jawaban 0.79, sitasi 0.80 |
| *Fase 9* | OpenAI `text-embedding-3-small` + `gpt-6.2-sol` | **belum dijalankan**: jaringan environment pengembangan memblokir api.openai.com |

Angka penyedia `fake` **bukan** ukuran kualitas sebenarnya (embedding palsu berbasis kata). Default
`RAG_MIN_SIMILARITY=0.2` sengaja rendah (lebih baik mengambil sedikit sumber ekstra daripada menolak
pertanyaan valid; LLM tetap menjawab "tidak cukup informasi" bila sumbernya tidak relevan). Nilai final
ditetapkan dari hasil evaluasi dengan OpenAI sungguhan saat deploy.
