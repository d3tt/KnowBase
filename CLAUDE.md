# Catatan untuk Claude (KnowBase)

- User menulis dalam Bahasa Indonesia dan sedang belajar: jelaskan keputusan teknis penting secara singkat dan ramah pemula.
- Kerjakan per fase sesuai PROJECT_PLAN.md; jangan lompat fase. Perbarui DEVELOPMENT_LOG.md setiap fase selesai.
- Jangan klaim fitur/tes berhasil tanpa benar-benar menjalankannya.
- Rahasia hanya di env backend. Jangan pernah taruh service-role key / OpenAI key di `apps/web`.
- Nama model OpenAI diambil dari env (`CHAT_MODEL`, `EMBEDDING_MODEL`); cek dokumentasi resmi sebelum menggantinya.
- Frontend: Next.js 16.5 — baca `apps/web/node_modules/next/dist/docs/` sebelum menulis kode Next.js (API berubah, mis. `error.tsx` memakai `retry`, bukan `reset`).
- Backend: `cd apps/api && uv run pytest && uv run ruff check . && uv run mypy app`.
- Frontend: `cd apps/web && pnpm test && pnpm lint && pnpm typecheck && pnpm build`.
