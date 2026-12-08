"""E2E Fase 6: koleksi -> pindah dokumen -> undang anggota -> penerima daftar lewat tautan ->
terima undangan -> peran member (tanpa tombol unggah) -> owner ubah peran & keluarkan."""

import os
import re
import uuid

from playwright.sync_api import expect, sync_playwright

from test_documents_flow import BASE, CHROME, SAMPLES, SHOTS, signup


def main() -> None:
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        owner_ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        page = owner_ctx.new_page()
        signup(page, "Ani Wijaya")

        # Koleksi baru
        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Koleksi", exact=True).click()
        page.get_by_role("button", name="Koleksi baru").click()
        page.get_by_label("Nama", exact=True).fill("Sumber Daya Manusia")
        page.get_by_label("Deskripsi (opsional)").fill("Kebijakan HR")
        page.get_by_role("button", name="Simpan").click()
        expect(page.get_by_text("Sumber Daya Manusia")).to_be_visible()
        print("OK buat koleksi")

        # Unggah lalu pindahkan dokumen ke koleksi baru
        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Dokumen", exact=True).first.click()
        page.get_by_role("button", name="Unggah dokumen").click()
        page.get_by_label("Pilih file PDF").set_input_files(str(SAMPLES / "Kebijakan Cuti Karyawan.pdf"))
        page.get_by_role("button", name="Unggah", exact=True).click()
        row = page.get_by_role("row").filter(has_text="Kebijakan Cuti Karyawan")
        expect(row.get_by_text("Siap")).to_be_visible(timeout=30000)
        row.get_by_role("button").last.click()
        page.get_by_role("menuitem", name="Ubah judul / koleksi").click()
        page.get_by_label("Judul", exact=True).fill("Kebijakan Cuti 2026")
        page.get_by_role("combobox", name="Koleksi").click()
        page.get_by_role("option", name="Sumber Daya Manusia").click()
        page.get_by_role("button", name="Simpan").click()
        moved = page.get_by_role("row").filter(has_text="Kebijakan Cuti 2026")
        expect(moved.get_by_text("Sumber Daya Manusia")).to_be_visible()
        print("OK ubah judul & pindah koleksi")

        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Koleksi", exact=True).click()
        expect(page.get_by_text("1 dokumen")).to_be_visible()
        page.screenshot(path=f"{SHOTS}/30-collections.png")

        # Undang anggota
        invitee_email = f"budi-{uuid.uuid4().hex[:6]}@contoh.id"
        page.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Tim", exact=True).click()
        page.get_by_label("Email", exact=True).fill(invitee_email)
        page.get_by_role("button", name="Buat undangan").click()
        link_box = page.get_by_label("Tautan undangan")
        expect(link_box).to_be_visible()
        link = link_box.input_value()
        assert re.match(rf"^{re.escape(BASE)}/invite#[A-Za-z0-9_-]{{40,}}$", link), link
        expect(page.get_by_role("listitem").filter(has_text=invitee_email)).to_be_visible()
        page.screenshot(path=f"{SHOTS}/31-team-invite.png")
        print("OK buat tautan undangan")

        # Penerima: buka tautan tanpa login -> daftar -> terima
        guest_ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        guest = guest_ctx.new_page()
        guest.goto(link)
        expect(guest.get_by_text("Anda diundang ke KnowBase")).to_be_visible()
        assert "#" not in guest.url  # token dihapus dari address bar
        guest.get_by_role("link", name="Daftar").click()
        guest.get_by_label("Nama lengkap").fill("Budi Santoso")
        guest.get_by_label("Email kerja").fill(invitee_email)
        guest.get_by_label("Password", exact=True).fill("rahasia123")
        guest.get_by_label("Ulangi password").fill("rahasia123")
        guest.get_by_role("button", name="Buat akun").click()
        expect(guest.get_by_text("Bergabung dengan Ani Wijaya Workspace")).to_be_visible(timeout=15000)
        guest.screenshot(path=f"{SHOTS}/32-invite-accept.png")
        guest.get_by_role("button", name="Terima undangan").click()
        expect(guest).to_have_url(re.compile(r"/dashboard$"), timeout=15000)
        expect(guest.get_by_text("Workspace: Ani Wijaya Workspace")).to_be_visible()
        print("OK penerima daftar & menerima undangan")

        guest.get_by_role("navigation", name="Navigasi utama").filter(visible=True).get_by_role("link", name="Dokumen", exact=True).first.click()
        expect(guest.get_by_text("Kebijakan Cuti 2026")).to_be_visible()
        expect(guest.get_by_role("button", name="Unggah dokumen")).to_have_count(0)
        print("OK member bisa melihat dokumen tetapi tidak bisa mengunggah")

        guest.get_by_role("button", name="Menu akun").click()
        expect(guest.get_by_text("Ganti organisasi")).to_be_visible()
        guest.get_by_role("menuitemradio", name="Budi Santoso Workspace").click()
        expect(guest.get_by_text("Workspace: Budi Santoso Workspace")).to_be_visible()
        print("OK ganti organisasi")

        # Owner: ubah peran lalu keluarkan
        page.reload()
        expect(page.get_by_text("Tidak ada undangan tertunda.")).to_be_visible()
        page.get_by_role("combobox", name="Peran Budi Santoso").click()
        page.get_by_role("option", name="Admin").click()
        expect(page.get_by_role("combobox", name="Peran Budi Santoso")).to_contain_text("Admin")
        page.get_by_role("button", name="Keluarkan Budi Santoso").click()
        page.get_by_role("button", name="Keluarkan", exact=True).click()
        expect(page.get_by_text("Budi Santoso")).to_have_count(0)
        print("OK owner ubah peran & keluarkan anggota")
        browser.close()


if __name__ == "__main__":
    main()
