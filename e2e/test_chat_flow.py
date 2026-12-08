"""E2E: unggah PDF contoh -> tanya -> jawaban streaming bersitasi -> panel sumber -> lanjutan ->
riwayat & muat ulang -> pertanyaan di luar dokumen -> tampilan mobile."""

import os
import re

from playwright.sync_api import expect, sync_playwright

from test_documents_flow import BASE, CHROME, SAMPLES, SHOTS, signup


def main() -> None:
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        signup(page, "Rina Kusuma")

        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Chat", exact=True).click()
        expect(page.get_by_text("Belum ada dokumen yang siap")).to_be_visible()
        print("OK empty state tanpa dokumen")

        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Dokumen", exact=True).first.click()
        for name in ["Kebijakan Cuti Karyawan", "Panduan IT dan Keamanan Informasi", "Buku Panduan Karyawan"]:
            page.get_by_role("button", name="Unggah dokumen").click()
            page.get_by_label("Pilih file PDF").set_input_files(str(SAMPLES / f"{name}.pdf"))
            page.get_by_role("button", name="Unggah", exact=True).click()
            expect(page.get_by_role("row").filter(has_text=name)).to_be_visible(timeout=15000)
        expect(page.get_by_text("Siap", exact=True)).to_have_count(3, timeout=30000)
        print("OK 3 dokumen diproses worker -> Siap")

        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Chat", exact=True).click()
        expect(page.get_by_role("heading", name="Tanya dokumen perusahaan")).to_be_visible()
        page.screenshot(path=f"{SHOTS}/20-chat-empty.png")

        box = page.get_by_role("textbox", name="Pertanyaan")
        box.fill("Berapa hari cuti tahunan untuk karyawan tetap?")
        box.press("Enter")
        answer = page.locator("p").filter(has_text="Berdasarkan dokumen").first
        expect(answer).to_contain_text("14", timeout=20000)
        expect(page).to_have_url(re.compile(r"/chat\?c=[0-9a-f-]+$"))
        print("OK jawaban mengalir + URL percakapan")

        cite = page.get_by_role("button", name="Lihat sumber 1").first
        cite.click()
        sources = page.get_by_role("list", name="Sumber jawaban").filter(visible=True)
        expect(sources).to_contain_text("Kebijakan Cuti Karyawan")
        expect(sources).to_contain_text("Halaman 1")
        expect(sources).to_contain_text("14 (empat belas)")
        page.screenshot(path=f"{SHOTS}/21-chat-answer-sources.png")
        print("OK sitasi -> panel sumber (judul, halaman, kutipan)")

        box.fill("Kalau karyawan kontrak, berapa hari?")
        box.press("Enter")
        try:
            expect(page.locator("p").filter(has_text="12 (dua belas)").first).to_be_visible(timeout=20000)
        except AssertionError:
            page.screenshot(path=f"{SHOTS}/debug-followup.png", full_page=True)
            raise
        print("OK pertanyaan lanjutan memakai konteks")

        history = page.get_by_role("button", name="Berapa hari cuti tahunan untuk karyawan tetap?", exact=True).filter(visible=True)
        expect(history).to_be_visible()
        url = page.url
        page.reload()
        expect(page.get_by_text("Kalau karyawan kontrak, berapa hari?")).to_be_visible(timeout=15000)
        expect(page.get_by_role("button", name="Lihat sumber 1").first).to_be_visible()
        assert page.url == url
        print("OK riwayat tersimpan setelah muat ulang")

        page.get_by_role("button", name="Percakapan baru").filter(visible=True).click()
        expect(page.get_by_role("heading", name="Tanya dokumen perusahaan")).to_be_visible()
        box.fill("Bagaimana resep nasi goreng yang enak?")
        box.press("Enter")
        expect(page.get_by_text("tidak memuat informasi yang cukup")).to_be_visible(timeout=20000)
        expect(page.get_by_role("button", name=re.compile("Lihat sumber"))).to_have_count(0)
        print("OK pertanyaan di luar dokumen -> tidak cukup informasi, tanpa sitasi")

        # Tampilan mobile: riwayat & sumber lewat panel geser
        mobile = browser.new_context(
            viewport={"width": 390, "height": 844}, storage_state=context.storage_state()
        )
        m = mobile.new_page()
        m.goto(url)
        expect(m.get_by_text("Kalau karyawan kontrak, berapa hari?")).to_be_visible(timeout=15000)
        m.get_by_role("button", name="Lihat sumber 1").first.click()
        expect(m.get_by_role("dialog").get_by_text("Kebijakan Cuti Karyawan").first).to_be_visible()
        m.screenshot(path=f"{SHOTS}/22-chat-mobile-sources.png")
        m.keyboard.press("Escape")
        m.get_by_role("button", name="Riwayat").click()
        expect(m.get_by_role("dialog").get_by_text("Percakapan baru")).to_be_visible()
        m.screenshot(path=f"{SHOTS}/23-chat-mobile-history.png")
        print("OK mobile: panel sumber & riwayat")
        browser.close()


if __name__ == "__main__":
    main()
