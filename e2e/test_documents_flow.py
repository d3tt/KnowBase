"""E2E: daftar -> halaman Dokumen kosong -> unggah PDF -> validasi file salah -> buka PDF -> hapus."""

import os
import re
import uuid
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("E2E_BASE_URL", "http://localhost:3000")
SHOTS = os.environ.get("E2E_SCREENSHOT_DIR", "/tmp/e2e-shots")
CHROME = os.environ.get("E2E_CHROME", "/usr/bin/google-chrome")
SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "pdf"


def signup(page, name: str) -> None:  # type: ignore[no-untyped-def]
    page.goto(f"{BASE}/signup")
    page.get_by_label("Nama lengkap").fill(name)
    page.get_by_label("Email kerja").fill(f"{name.split()[0].lower()}-{uuid.uuid4().hex[:6]}@contoh.id")
    page.get_by_label("Password", exact=True).fill("rahasia123")
    page.get_by_label("Ulangi password").fill("rahasia123")
    page.get_by_role("button", name="Buat akun").click()
    expect(page).to_have_url(re.compile(r"/dashboard$"), timeout=15000)


def main() -> None:
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()
        signup(page, "Dewi Lestari")

        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Dokumen", exact=True).click()
        expect(page.get_by_role("heading", name="Belum ada dokumen")).to_be_visible()
        print("OK empty state")

        # File bukan PDF ditolak di browser
        page.get_by_role("button", name="Unggah dokumen").click()
        page.get_by_label("Pilih file PDF").set_input_files(
            files=[{"name": "catatan.txt", "mimeType": "text/plain", "buffer": b"halo"}]
        )
        expect(page.get_by_text("Saat ini hanya file PDF yang didukung.")).to_be_visible()
        print("OK client-side validation")

        # Unggah PDF asli
        page.get_by_label("Pilih file PDF").set_input_files(str(SAMPLES / "Kebijakan Cuti Karyawan.pdf"))
        page.screenshot(path=f"{SHOTS}/10-upload-dialog.png")
        page.get_by_role("button", name="Unggah", exact=True).click()
        row = page.get_by_role("row").filter(has_text="Kebijakan Cuti Karyawan")
        expect(row).to_be_visible(timeout=15000)
        expect(row.get_by_text(re.compile("Menunggu|Diproses|Siap"))).to_be_visible()
        print("OK upload")

        # Duplikat ditolak oleh server
        page.get_by_role("button", name="Unggah dokumen").click()
        page.get_by_label("Pilih file PDF").set_input_files(str(SAMPLES / "Kebijakan Cuti Karyawan.pdf"))
        page.get_by_role("button", name="Unggah", exact=True).click()
        expect(page.get_by_text(re.compile("File yang sama sudah diunggah"))).to_be_visible()
        page.get_by_role("button", name="Batal").click()
        print("OK duplicate rejected")

        page.get_by_role("button", name="Unggah dokumen").click()
        page.get_by_label("Pilih file PDF").set_input_files(str(SAMPLES / "Panduan IT dan Keamanan Informasi.pdf"))
        page.get_by_role("button", name="Unggah", exact=True).click()
        expect(page.get_by_role("row").filter(has_text="Panduan IT")).to_be_visible(timeout=15000)
        page.screenshot(path=f"{SHOTS}/11-documents.png")

        # Pencarian
        page.get_by_label("Cari dokumen").fill("panduan")
        expect(page.get_by_role("row").filter(has_text="Kebijakan Cuti")).to_have_count(0)
        page.get_by_label("Cari dokumen").fill("")
        print("OK search")

        # Buka PDF di tab baru (signed URL)
        with context.expect_page() as new_page_info:
            page.get_by_role("button", name="Aksi untuk Kebijakan Cuti Karyawan").click()
            page.get_by_role("menuitem", name="Buka PDF").click()
        pdf_tab = new_page_info.value
        expect(pdf_tab).to_have_url(re.compile(r"/dev-files/"), timeout=10000)
        pdf_tab.close()
        print("OK open signed url")

        # Hapus
        page.get_by_role("button", name="Aksi untuk Kebijakan Cuti Karyawan").click()
        page.get_by_role("menuitem", name="Hapus").click()
        page.get_by_role("alertdialog").get_by_role("button", name="Hapus").click()
        expect(page.get_by_role("row").filter(has_text="Kebijakan Cuti")).to_have_count(0, timeout=10000)
        print("OK delete")
        browser.close()


if __name__ == "__main__":
    main()
