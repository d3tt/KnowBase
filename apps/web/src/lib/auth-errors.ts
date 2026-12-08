/** Terjemahkan pesan error Supabase Auth ke Bahasa Indonesia yang ramah. */
export function authErrorMessage(
  error: { message?: string; code?: string } | null | undefined,
): string {
  const code = error?.code ?? "";
  const msg = (error?.message ?? "").toLowerCase();
  if (code === "invalid_credentials" || msg.includes("invalid login credentials"))
    return "Email atau password salah.";
  if (code === "email_not_confirmed" || msg.includes("email not confirmed"))
    return "Email belum dikonfirmasi. Buka tautan konfirmasi yang kami kirim ke email Anda.";
  if (code === "user_already_exists" || msg.includes("already registered"))
    return "Email ini sudah terdaftar. Silakan masuk.";
  if (code === "weak_password" || msg.includes("password should"))
    return "Password terlalu lemah. Gunakan minimal 8 karakter dengan kombinasi huruf dan angka.";
  if (code.startsWith("over_") || msg.includes("rate limit"))
    return "Terlalu banyak percobaan. Tunggu beberapa menit lalu coba lagi.";
  if (msg.includes("fetch") || msg.includes("network"))
    return "Tidak dapat terhubung ke layanan login. Periksa koneksi internet Anda.";
  return "Terjadi kesalahan saat memproses permintaan. Silakan coba lagi.";
}
