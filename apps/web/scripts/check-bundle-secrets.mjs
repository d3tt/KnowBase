// Pastikan tidak ada rahasia backend yang ikut ke JavaScript yang dikirim ke browser.
// Jalankan setelah `pnpm build`: node scripts/check-bundle-secrets.mjs
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

const ROOT = new URL("../.next/static", import.meta.url).pathname;
const PATTERNS = [
  /sb_secret_[A-Za-z0-9_-]{10,}/, // Supabase secret key
  /\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}/, // OpenAI API key
  /service_role/, // JWT/teks service role Supabase
  /SUPABASE_SECRET_KEY|SUPABASE_SERVICE_ROLE_KEY|OPENAI_API_KEY|DATABASE_URL/,
];

function* files(dir) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) yield* files(path);
    else if (/\.(js|mjs|css|json|html|txt|map)$/.test(name)) yield path;
  }
}

let count = 0;
const leaks = [];
for (const file of files(ROOT)) {
  count += 1;
  const text = readFileSync(file, "utf8");
  for (const pattern of PATTERNS) {
    if (pattern.test(text)) leaks.push(`${file}: ${pattern}`);
  }
}
if (!count) {
  console.error("Tidak ada file di .next/static. Jalankan `pnpm build` dulu.");
  process.exit(1);
}
if (leaks.length) {
  console.error("Kemungkinan rahasia bocor ke bundle browser:\n" + leaks.join("\n"));
  process.exit(1);
}
console.log(`OK: ${count} file bundle diperiksa, tidak ada rahasia backend.`);
