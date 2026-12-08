"""Tes unit ekstraksi, pembersihan, dan chunking (tanpa database)."""

from app.modules.ingestion.chunk import chunk_pages, embedding_input, estimate_tokens
from app.modules.ingestion.clean import clean_pages
from app.modules.ingestion.extract import PageText, extract_pages
from tests.pdfs import make_pdf


def test_extract_pages_keeps_page_numbers():
    pages = extract_pages(make_pdf(["Halaman satu berisi cuti.", "Halaman dua berisi laptop."]))
    assert [p.page_number for p in pages] == [1, 2]
    assert "cuti" in pages[0].text and "laptop" in pages[1].text


def test_clean_removes_repeated_header_footer_and_page_numbers():
    pages = [
        PageText(i, f"PT Contoh Sejahtera - Rahasia\nIsi unik halaman {w}.\n{i}")
        for i, w in enumerate(["alpha", "beta", "gamma", "delta"], start=1)
    ]
    cleaned = clean_pages(pages)
    for page in cleaned:
        assert "Rahasia" not in page.text
        assert page.text.startswith("Isi unik halaman")
        assert not page.text.rstrip().endswith(str(page.page_number))


def test_clean_joins_hyphenated_words_and_wrapped_lines():
    [page] = clean_pages(
        [PageText(1, "Karyawan wajib mengisi formu-\nlir cuti\nsebelum tanggal 10.")]
    )
    assert "formulir cuti sebelum tanggal 10." in page.text


def test_chunks_never_cross_pages_and_respect_size():
    long_text = " ".join(f"Kalimat nomor {i} tentang kebijakan kerja." for i in range(200))
    pages = [PageText(1, long_text), PageText(2, "Pendek saja.")]
    chunks = chunk_pages(pages, target_chars=500, overlap_chars=80)
    assert {c.page_number for c in chunks} == {1, 2}
    assert all(len(c.content) <= 500 for c in chunks)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    assert chunks[-1].page_number == 2 and chunks[-1].content == "Pendek saja."
    page1 = [c for c in chunks if c.page_number == 1]
    # overlap: awal chunk berikutnya mengulang akhir chunk sebelumnya
    assert page1[1].content.split("\n")[0] in page1[0].content


def test_chunks_do_not_split_words():
    words = " ".join(["panjangsekali"] * 300)  # satu paragraf tanpa titik
    chunks = chunk_pages([PageText(1, words)], target_chars=300, overlap_chars=0)
    for chunk in chunks:
        assert all(w == "panjangsekali" for w in chunk.content.split())


def test_empty_pages_produce_no_chunks():
    assert chunk_pages([PageText(1, "   ")], target_chars=300, overlap_chars=50) == []


def test_embedding_input_and_token_estimate():
    [chunk] = chunk_pages([PageText(3, "Isi.")], target_chars=300, overlap_chars=0)
    text = embedding_input("Kebijakan Cuti", chunk)
    assert text.startswith("Dokumen: Kebijakan Cuti\nHalaman 3")
    assert estimate_tokens("a" * 40) == 10
