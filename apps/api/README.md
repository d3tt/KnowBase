# KnowBase API (FastAPI)

Backend KnowBase. Lihat [README utama](../../README.md) untuk gambaran proyek.

## Menjalankan

```bash
uv sync                      # pasang dependency ke .venv
cp .env.example .env         # lalu isi nilainya
uv run uvicorn app.main:app --reload --port 8000
```

- Health check: http://localhost:8000/health
- Dokumentasi API interaktif (hanya di development): http://localhost:8000/docs

## Perintah kualitas kode

```bash
uv run pytest                # tes
uv run ruff check .          # lint
uv run ruff format .         # rapikan format
uv run mypy app              # cek tipe
```

## Struktur

```
app/
  main.py          # create_app(): CORS, middleware, error handler, router
  core/
    config.py      # Settings dari environment (pydantic-settings)
    errors.py      # format error standar {"error": {...}}
    middleware.py  # X-Request-ID + log akses
    deps.py        # dependency FastAPI bersama
  api/
    health.py      # GET /health
tests/             # pytest
```
