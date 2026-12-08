"""Menjalankan migrasi SQL ke database LOKAL / TES.

Di Supabase, migrasi yang sama diterapkan lewat Supabase CLI (`supabase db push`)
atau dashboard. Script ini dipakai untuk Postgres lokal (Docker) dan CI:

    uv run python -m app.db.migrate --shim

--shim  : jalankan dulu `supabase/local/00_supabase_shim.sql` (meniru schema auth Supabase).
File yang diawali komentar `-- supabase-only` dilewati.
"""

import argparse
import os
import sys
from pathlib import Path

import psycopg

REPO_ROOT = Path(__file__).resolve().parents[4]
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"
SHIM_FILE = REPO_ROOT / "supabase" / "local" / "00_supabase_shim.sql"


def _plain_url(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def run(database_url: str, *, shim: bool) -> list[str]:
    applied: list[str] = []
    with psycopg.connect(_plain_url(database_url), autocommit=True) as conn:
        if shim:
            conn.execute(SHIM_FILE.read_text(encoding="utf-8"))
        conn.execute(
            "create table if not exists public.knowbase_migrations ("
            " filename text primary key, applied_at timestamptz not null default now())"
        )
        done = {r[0] for r in conn.execute("select filename from public.knowbase_migrations")}
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            if path.name in done or sql.lstrip().startswith("-- supabase-only"):
                continue
            with conn.transaction():
                conn.execute(sql)
                conn.execute(
                    "insert into public.knowbase_migrations (filename) values (%s)", (path.name,)
                )
            applied.append(path.name)
    return applied


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shim", action="store_true")
    args = parser.parse_args()
    url = os.environ.get("DATABASE_ADMIN_URL") or os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Set DATABASE_ADMIN_URL (atau DATABASE_URL) terlebih dahulu.")
    for name in run(url, shim=args.shim):
        print(f"applied {name}")


if __name__ == "__main__":
    main()
