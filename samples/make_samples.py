"""Membuat PDF contoh dokumen perusahaan fiktif (PT Nusantara Teknologi) untuk demo & evaluasi RAG.

    uv run --project apps/api python samples/make_samples.py   # hasil di samples/pdf/
"""

from pathlib import Path

import pymupdf

OUT = Path(__file__).parent / "pdf"

DOCS: dict[str, list[str]] = {
    "Kebijakan Cuti Karyawan.pdf": [
        "KEBIJAKAN CUTI KARYAWAN\nPT Nusantara Teknologi\nNomor: HR-POL-004 | Berlaku sejak 1 Januari 2026\n\n"
        "1. Tujuan\nKebijakan ini mengatur hak cuti karyawan tetap dan karyawan kontrak agar "
        "keseimbangan kerja dan kehidupan pribadi tetap terjaga.\n\n"
        "2. Cuti Tahunan\nSetiap karyawan tetap yang telah bekerja minimal 12 bulan berturut-turut "
        "berhak atas cuti tahunan sebanyak 14 (empat belas) hari kerja per tahun. Karyawan kontrak "
        "berhak atas 12 (dua belas) hari kerja per tahun setelah masa kerja 12 bulan.\n\n"
        "Sisa cuti tahunan dapat dibawa ke tahun berikutnya paling banyak 5 (lima) hari dan harus "
        "digunakan sebelum 31 Maret tahun berikutnya. Sisa cuti yang melebihi ketentuan ini hangus.",
        "3. Prosedur Pengajuan Cuti\nPengajuan cuti tahunan dilakukan melalui aplikasi HRIS paling "
        "lambat 7 (tujuh) hari kerja sebelum tanggal cuti. Pengajuan harus disetujui oleh atasan "
        "langsung. Cuti lebih dari 5 hari berturut-turut memerlukan persetujuan Kepala Divisi.\n\n"
        "4. Cuti Sakit\nKaryawan yang sakit wajib memberi tahu atasan sebelum pukul 09.00 WIB. Sakit "
        "lebih dari 2 (dua) hari wajib disertai surat keterangan dokter.\n\n"
        "5. Cuti Melahirkan dan Ayah\nKaryawan perempuan berhak atas cuti melahirkan selama 3 (tiga) "
        "bulan. Karyawan laki-laki berhak atas cuti ayah selama 5 (lima) hari kerja saat istri "
        "melahirkan.\n\n6. Cuti Khusus\nCuti menikah diberikan 3 hari kerja. Cuti duka karena "
        "anggota keluarga inti meninggal dunia diberikan 2 hari kerja.",
    ],
    "Panduan IT dan Keamanan Informasi.pdf": [
        "PANDUAN IT DAN KEAMANAN INFORMASI\nPT Nusantara Teknologi | Divisi IT\n\n"
        "1. Reset Password\nPassword akun kantor wajib diganti setiap 90 hari. Panjang password "
        "minimal 12 karakter dan harus mengandung huruf besar, huruf kecil, angka, dan simbol. "
        "Jika lupa password, buka portal https://sso.nusantara.example/reset atau hubungi Helpdesk "
        "IT di ekstensi 1234.\n\n2. Koneksi VPN\nAkses sistem internal dari luar kantor wajib "
        "menggunakan VPN GlobalProtect. Unduh aplikasi dari portal IT, lalu masuk dengan akun SSO "
        "dan kode autentikasi dua faktor (2FA).",
        "3. Laptop Kantor\nLaptop kantor hanya boleh digunakan untuk keperluan pekerjaan. Instalasi "
        "aplikasi di luar daftar yang disetujui harus diajukan melalui tiket Helpdesk. Kehilangan "
        "laptop wajib dilaporkan ke IT dalam waktu 1 x 24 jam.\n\n4. Email Phishing\nJangan membuka "
        "lampiran atau tautan dari pengirim yang tidak dikenal. Laporkan email mencurigakan dengan "
        "tombol 'Report Phishing' di Outlook.\n\n5. Jam Layanan Helpdesk\nHelpdesk IT melayani "
        "Senin sampai Jumat pukul 08.00 sampai 18.00 WIB. Di luar jam tersebut, hubungi nomor darurat "
        "IT 0811-0000-1234 hanya untuk gangguan kritis.",
    ],
    "Buku Panduan Karyawan.pdf": [
        "BUKU PANDUAN KARYAWAN\nPT Nusantara Teknologi\n\n1. Jam Kerja\nJam kerja kantor adalah Senin "
        "sampai Jumat pukul 08.30 sampai 17.30 WIB dengan istirahat 60 menit. Karyawan dapat "
        "bekerja dari rumah (WFH) maksimal 2 hari per minggu dengan persetujuan atasan.\n\n"
        "2. Penggantian Biaya (Reimbursement)\nBiaya perjalanan dinas, transportasi, dan makan "
        "lembur dapat diganti dengan melampirkan bukti pembayaran asli. Klaim diajukan melalui "
        "aplikasi HRIS paling lambat 30 hari setelah tanggal transaksi. Batas makan lembur adalah "
        "Rp75.000 per hari.",
        "3. Kode Etik\nKaryawan wajib menjaga kerahasiaan informasi perusahaan, menghindari "
        "konflik kepentingan, dan tidak menerima hadiah dari vendor dengan nilai di atas Rp500.000.\n\n"
        "4. Evaluasi Kinerja\nEvaluasi kinerja dilakukan dua kali setahun, pada bulan Juni dan "
        "Desember. Hasil evaluasi menjadi dasar kenaikan gaji dan bonus tahunan.\n\n"
        "5. Asuransi Kesehatan\nKaryawan tetap beserta pasangan dan maksimal 3 anak terdaftar dalam "
        "asuransi kesehatan swasta dan BPJS Kesehatan sejak hari pertama bekerja.",
    ],
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, pages in DOCS.items():
        doc = pymupdf.open()
        for text in pages:
            page = doc.new_page()
            page.insert_textbox(pymupdf.Rect(60, 60, 550, 790), text, fontsize=11)
            page.insert_text((60, 815), f"{name.removesuffix('.pdf')} - Halaman {page.number + 1}", fontsize=8)
        doc.save(OUT / name)
        doc.close()
        print("created", OUT / name)


if __name__ == "__main__":
    main()
