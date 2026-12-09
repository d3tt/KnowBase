"""Audit aksesibilitas otomatis (axe-core, standar WCAG 2.1 A/AA) untuk semua halaman utama,
di desktop dan mobile. Gagal bila ada pelanggaran tingkat 'serious' atau 'critical'."""

import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from test_documents_flow import BASE, CHROME, SAMPLES, SHOTS, signup

AXE = Path(__file__).resolve().parents[1] / "apps" / "web" / "node_modules" / "axe-core" / "axe.min.js"


def audit(page, name: str) -> list[str]:  # type: ignore[no-untyped-def]
    # Tunggu transisi CSS (mis. tombol dari disabled ke aktif) selesai agar kontras terukur benar.
    page.wait_for_timeout(400)
    page.add_script_tag(path=str(AXE))
    result = page.evaluate(
        """async () => await axe.run(document, {
            runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] }
        })"""
    )
    problems = []
    for v in result["violations"]:
        targets = [", ".join(n["target"]) for n in v["nodes"][:3]]
        line = f"[{v['impact']}] {name}: {v['id']} - {v['help']} ({len(v['nodes'])}x) {targets}"
        print(line)
        if v["impact"] in ("serious", "critical"):
            problems.append(line)
    return problems


def main() -> None:
    os.makedirs(SHOTS, exist_ok=True)
    problems: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for label, viewport in [("desktop", {"width": 1280, "height": 860}), ("mobile", {"width": 390, "height": 844})]:
            ctx = browser.new_context(viewport=viewport)
            page = ctx.new_page()
            for path in ["/", "/login", "/signup"]:
                page.goto(f"{BASE}{path}")
                page.wait_for_load_state("networkidle")
                problems += audit(page, f"{label} {path}")
            signup(page, f"Audit {label.title()}")
            if label == "desktop":
                page.goto(f"{BASE}/documents")
                page.get_by_role("button", name="Unggah dokumen").click()
                page.get_by_label("Pilih file PDF").set_input_files(str(SAMPLES / "Kebijakan Cuti Karyawan.pdf"))
                problems += audit(page, f"{label} upload-dialog")
                page.get_by_role("button", name="Unggah", exact=True).click()
                expect(page.get_by_text("Siap", exact=True)).to_be_visible(timeout=30000)
                page.goto(f"{BASE}/chat")
                box = page.get_by_role("textbox", name="Pertanyaan")
                box.fill("Berapa hari cuti tahunan untuk karyawan tetap?")
                box.press("Enter")
                expect(page.get_by_role("button", name="Lihat sumber 1").first).to_be_visible(timeout=20000)
                problems += audit(page, f"{label} chat-with-answer")
            for path in ["/dashboard", "/documents", "/chat", "/collections", "/team"]:
                page.goto(f"{BASE}{path}")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(500)
                problems += audit(page, f"{label} {path}")
                page.screenshot(path=f"{SHOTS}/a11y-{label}-{re.sub(r'[^a-z]', '', path) or 'home'}.png")
            ctx.close()
        browser.close()
    if problems:
        print(f"\n{len(problems)} pelanggaran serius/kritis")
        sys.exit(1)
    print("OK tidak ada pelanggaran aksesibilitas serius/kritis")


if __name__ == "__main__":
    main()
