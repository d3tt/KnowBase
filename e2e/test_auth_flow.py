"""E2E: daftar -> dashboard -> keluar -> proteksi halaman -> login salah -> login benar.

Butuh web (3000), API (8000), Postgres, dan mock Supabase Auth (54321) berjalan.
Jalankan: E2E_BASE_URL=http://localhost:3000 python e2e/test_auth_flow.py
"""

import os
import re
import uuid

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("E2E_BASE_URL", "http://localhost:3000")
SHOTS = os.environ.get("E2E_SCREENSHOT_DIR", "/tmp/e2e-shots")
CHROME = os.environ.get("E2E_CHROME", "/usr/bin/google-chrome")


def main() -> None:
    os.makedirs(SHOTS, exist_ok=True)
    email = f"rina-{uuid.uuid4().hex[:6]}@contoh.id"
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1280, "height": 800})

        # 1. Daftar
        page.goto(f"{BASE}/")
        page.get_by_role("link", name="Buat akun gratis").click()
        expect(page).to_have_url(re.compile(r"/signup$"))
        page.get_by_label("Nama lengkap").fill("Rina Kusuma")
        page.get_by_label("Email kerja").fill(email)
        page.get_by_label("Password", exact=True).fill("rahasia123")
        page.get_by_label("Ulangi password").fill("rahasia123")
        page.screenshot(path=f"{SHOTS}/01-signup.png")
        page.get_by_role("button", name="Buat akun").click()

        # 2. Dashboard dengan organisasi yang dibuat otomatis
        expect(page).to_have_url(re.compile(r"/dashboard$"), timeout=15000)
        expect(page.get_by_role("heading", name="Selamat datang, Rina")).to_be_visible()
        expect(page.get_by_text("Workspace: Rina Kusuma Workspace")).to_be_visible()
        expect(page.get_by_text("Backend terhubung").filter(visible=True)).to_be_visible()
        page.screenshot(path=f"{SHOTS}/02-dashboard.png")
        print("OK signup -> dashboard")

        # 3. Keluar
        page.get_by_role("button", name="Menu akun").click()
        page.get_by_role("menuitem", name="Keluar").click()
        expect(page).to_have_url(re.compile(r"/login"), timeout=10000)
        print("OK logout")

        # 4. Halaman aplikasi tanpa login -> diarahkan ke login dengan ?next=
        page.goto(f"{BASE}/dashboard")
        expect(page).to_have_url(re.compile(r"/login\?next=%2Fdashboard"), timeout=10000)
        print("OK guard redirect")

        # 5. Password salah
        page.get_by_label("Email").fill(email)
        page.get_by_label("Password").fill("salah12345")
        page.get_by_role("button", name="Masuk").click()
        expect(page.get_by_text("Email atau password salah.")).to_be_visible()
        page.screenshot(path=f"{SHOTS}/03-login-error.png")
        print("OK wrong password message")

        # 6. Password benar -> kembali ke halaman tujuan
        page.get_by_label("Password").fill("rahasia123")
        page.get_by_role("button", name="Masuk").click()
        expect(page).to_have_url(re.compile(r"/dashboard$"), timeout=10000)
        print("OK login")

        # 7. Tampilan mobile: menu navigasi lewat tombol
        page.set_viewport_size({"width": 390, "height": 800})
        page.get_by_role("button", name="Buka menu").click()
        expect(page.get_by_role("link", name="Dashboard")).to_be_visible()
        page.screenshot(path=f"{SHOTS}/04-mobile-menu.png")
        print("OK mobile menu")
        browser.close()


if __name__ == "__main__":
    main()
