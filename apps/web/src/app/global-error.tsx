"use client"; // Menangani error di root layout; harus punya <html> dan <body> sendiri.

export default function GlobalError({ error, retry }: { error: unknown; retry: () => void }) {
  console.error(error);
  return (
    <html lang="id">
      <body
        style={{ fontFamily: "system-ui, sans-serif", padding: "4rem 1.5rem", textAlign: "center" }}
      >
        <h1>Terjadi kesalahan</h1>
        <p>Aplikasi gagal dimuat. Silakan coba lagi.</p>
        <button type="button" onClick={() => retry()}>
          Coba lagi
        </button>
      </body>
    </html>
  );
}
