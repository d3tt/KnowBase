"""Script evaluasi RAG bisa dijalankan end-to-end dan membersihkan organisasi sementara."""

import argparse
import sys
from pathlib import Path

from app.eval.run import run

SAMPLES = Path(__file__).resolve().parents[3] / "samples"


def test_eval_runs_on_sample_pdfs(database, settings, admin_conn, tmp_path):  # type: ignore[no-untyped-def]
    sys.path.insert(0, str(SAMPLES))
    import make_samples  # type: ignore[import-not-found]

    make_samples.OUT = tmp_path
    make_samples.main()
    args = argparse.Namespace(pdf_dir=str(tmp_path), k=5, answers=True, keep=False, json=None)
    report = run(args, settings=settings, database=database)

    summary = report["summary"]
    assert len(report["rows"]) == 24
    assert summary["recall_at_k"] >= 0.9  # dengan penyedia palsu pun halaman benar ditemukan
    assert 0 <= summary["suggested_min_similarity"] <= 1
    assert "answer_accuracy" in summary and "citation_accuracy" in summary
    leftover = admin_conn.execute("select count(*) from organizations where name = 'Eval KnowBase'")
    assert leftover.fetchone()[0] == 0
