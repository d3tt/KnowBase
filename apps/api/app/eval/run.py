"""Evaluasi kualitas retrieval & jawaban RAG pada dokumen contoh.

    # 1) buat PDF contoh
    uv run python ../../samples/make_samples.py
    # 2) jalankan evaluasi (memakai DATABASE_URL & AI_PROVIDER dari env / .env)
    uv run python -m app.eval.run --pdf-dir ../../samples/pdf [--answers] [--json hasil.json]

Script ini membuat organisasi sementara "Eval ...", mengindeks PDF, mengukur:
* recall@k  : apakah halaman yang benar ada di k hasil teratas,
* MRR       : rata-rata 1/peringkat halaman yang benar,
* sebaran skor kemiripan pertanyaan yang bisa vs tidak bisa dijawab -> saran RAG_MIN_SIMILARITY,
* (--answers) akurasi jawaban: kata kunci ada, sitasi menunjuk halaman benar, pertanyaan di luar
  dokumen dijawab "tidak cukup informasi".
Organisasi sementara dihapus di akhir (kecuali --keep).
"""

import argparse
import hashlib
import json
import statistics
import sys
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from app.ai.factory import build_providers
from app.ai.providers import EmbeddingProvider
from app.core.config import Settings
from app.db.models import Collection, Document, DocumentChunk, Organization
from app.db.session import Database, create_db_engine
from app.modules.chat.rag import Delta, RagEngine, RagResult
from app.modules.ingestion.chunk import chunk_pages, embedding_input
from app.modules.ingestion.clean import clean_pages
from app.modules.ingestion.extract import extract_pages

QUESTIONS = Path(__file__).with_name("questions.json")


def index_pdf(
    db: Session,
    *,
    org_id: uuid.UUID,
    collection_id: uuid.UUID,
    title: str,
    data: bytes,
    embeddings: EmbeddingProvider,
    settings: Settings,
) -> int:
    pages = clean_pages(extract_pages(data))
    chunks = chunk_pages(
        pages, target_chars=settings.chunk_target_chars, overlap_chars=settings.chunk_overlap_chars
    )
    vectors = embeddings.embed([embedding_input(title, c) for c in chunks])
    doc = Document(
        organization_id=org_id,
        collection_id=collection_id,
        title=title,
        original_filename=f"{title}.pdf",
        storage_path=f"eval/{uuid.uuid4()}.pdf",
        mime_type="application/pdf",
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        page_count=len(pages),
        status="ready",
    )
    db.add(doc)
    db.flush()
    db.execute(
        insert(DocumentChunk),
        [
            {
                "document_id": doc.id,
                "organization_id": org_id,
                "collection_id": collection_id,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "content": c.content,
                "token_count": c.token_count,
                "embedding": v,
                "embedding_model": embeddings.model,
            }
            for c, v in zip(chunks, vectors, strict=True)
        ],
    )
    return len(chunks)


def suggest_threshold(answerable: list[float]) -> float:
    """Ambang = sedikit di bawah skor terendah pertanyaan yang bisa dijawab, supaya pertanyaan
    valid tidak ditolak. Pertanyaan di luar dokumen yang skornya di atas ambang tetap aman:
    LLM akan menjawab "tidak cukup informasi" (lapisan pengaman kedua)."""
    return round(max(0.0, min(answerable) - 0.03), 2) if answerable else 0.0


def run(
    args: argparse.Namespace,
    settings: Settings | None = None,
    database: Database | None = None,
) -> dict[str, Any]:
    settings = settings or Settings()
    providers = build_providers(settings)
    if providers is None:
        sys.exit("AI belum dikonfigurasi (OPENAI_API_KEY kosong dan AI_PROVIDER bukan fake).")
    embeddings, chat = providers
    engine = RagEngine(embeddings, chat, settings)
    database = database or Database(create_db_engine(settings))
    spec = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    k = args.k

    with database.session_factory() as db:
        org = Organization(name="Eval KnowBase", slug=f"eval-{uuid.uuid4().hex[:12]}")
        db.add(org)
        db.flush()
        collection = Collection(organization_id=org.id, name="Eval")
        db.add(collection)
        db.flush()
        org_id, collection_id = org.id, collection.id
        total_chunks = 0
        for pdf in sorted(Path(args.pdf_dir).glob("*.pdf")):
            total_chunks += index_pdf(
                db,
                org_id=org_id,
                collection_id=collection_id,
                title=pdf.stem,
                data=pdf.read_bytes(),
                embeddings=embeddings,
                settings=settings,
            )
        db.commit()

        rows: list[dict[str, Any]] = []
        try:
            for item in spec:
                hits = engine.retrieve(
                    db, organization_id=org_id, query=item["q"], top_k=k, min_similarity=0.0
                )
                db.commit()
                rank = next(
                    (
                        i + 1
                        for i, h in enumerate(hits)
                        if h.document_title == item["doc"] and h.page_number == item["page"]
                    ),
                    None,
                )
                row: dict[str, Any] = {
                    "q": item["q"],
                    "answerable": item["doc"] is not None,
                    "rank": rank,
                    "top_similarity": round(hits[0].similarity, 4) if hits else 0.0,
                    "correct_similarity": round(hits[rank - 1].similarity, 4) if rank else None,
                }
                if args.answers:
                    result: RagResult | None = None
                    for event in engine.answer_stream(
                        db, organization_id=org_id, question=item["q"]
                    ):
                        if not isinstance(event, Delta):
                            result = event
                    assert result is not None
                    pages = {
                        (s.chunk.document_title, s.chunk.page_number) for s in result.citations
                    }
                    row["outcome"] = result.outcome
                    row["answer"] = result.answer
                    if item["doc"] is None:
                        row["answer_ok"] = result.outcome != "answered"
                    else:
                        row["answer_ok"] = (
                            result.outcome == "answered" and item["expect"] in result.answer
                        )
                        row["citation_ok"] = (item["doc"], item["page"]) in pages
                rows.append(row)
        finally:
            if not args.keep:
                db.rollback()
                db.execute(delete(Organization).where(Organization.id == org_id))
                db.commit()

    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    found = [r for r in answerable if r["rank"]]
    pos = [r["correct_similarity"] for r in found]
    neg = [r["top_similarity"] for r in unanswerable]
    summary: dict[str, Any] = {
        "embedding_model": embeddings.model,
        "chat_model": chat.model if args.answers else None,
        "chunks": total_chunks,
        "k": k,
        "recall_at_1": round(sum(1 for r in found if r["rank"] == 1) / len(answerable), 3),
        "recall_at_k": round(len(found) / len(answerable), 3),
        "mrr": round(sum(1 / r["rank"] for r in found) / len(answerable), 3),
        "answerable_similarity": {
            "min": min(pos, default=None),
            "median": statistics.median(pos) if pos else None,
        },
        "unanswerable_top_similarity": {"max": max(neg, default=None)},
        "suggested_min_similarity": suggest_threshold(pos),
        "separable": bool(pos and neg and min(pos) > max(neg)),
        "current_min_similarity": settings.rag_min_similarity,
    }
    if args.answers:
        summary["answer_accuracy"] = round(sum(r["answer_ok"] for r in rows) / len(rows), 3)
        summary["citation_accuracy"] = round(
            sum(r.get("citation_ok", False) for r in answerable) / len(answerable), 3
        )
    return {"summary": summary, "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--pdf-dir", default="../../samples/pdf")
    parser.add_argument("-k", type=int, default=8)
    parser.add_argument("--answers", action="store_true", help="juga uji jawaban LLM (berbiaya)")
    parser.add_argument("--keep", action="store_true", help="jangan hapus organisasi eval")
    parser.add_argument("--json", help="simpan hasil lengkap ke file JSON")
    args = parser.parse_args()
    if not list(Path(args.pdf_dir).glob("*.pdf")):
        sys.exit(f"Tidak ada PDF di {args.pdf_dir}. Jalankan samples/make_samples.py dulu.")
    report = run(args)
    for r in report["rows"]:
        mark = "-" if not r["answerable"] else (f"#{r['rank']}" if r["rank"] else "MISS")
        extra = ""
        if "answer_ok" in r:
            extra = f" jawaban={'OK' if r['answer_ok'] else 'SALAH'}"
            if r["answerable"]:
                extra += f" sitasi={'OK' if r.get('citation_ok') else 'SALAH'}"
        print(f"{mark:>5}  top={r['top_similarity']:.3f}{extra}  {r['q']}")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    if args.json:
        Path(args.json).write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )


if __name__ == "__main__":
    main()
