/**
 * Token undangan dibawa di bagian "#" URL (`/invite#<token>`): bagian ini tidak pernah dikirim
 * browser ke server mana pun, jadi tidak tercatat di log. Selama user login/daftar, token disimpan
 * sementara di localStorage agar bisa dilanjutkan setelahnya.
 */
const KEY = "knowbase.pendingInvite";
const TTL_MS = 7 * 24 * 60 * 60 * 1000;

export function inviteUrl(origin: string, token: string): string {
  return `${origin}/invite#${token}`;
}

export function savePendingInvite(token: string): void {
  window.localStorage.setItem(KEY, JSON.stringify({ token, at: Date.now() }));
}

export function getPendingInvite(): string | null {
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return null;
    const { token, at } = JSON.parse(raw) as { token?: string; at?: number };
    if (!token || !at || Date.now() - at > TTL_MS) {
      window.localStorage.removeItem(KEY);
      return null;
    }
    return token;
  } catch {
    return null;
  }
}

export function clearPendingInvite(): void {
  window.localStorage.removeItem(KEY);
}

/** Ambil token dari hash URL (sekali), simpan, lalu hapus dari address bar. */
export function takeInviteTokenFromUrl(): string | null {
  const hash = window.location.hash.replace(/^#/, "").trim();
  if (hash && /^[A-Za-z0-9_-]{20,200}$/.test(hash)) {
    savePendingInvite(hash);
    window.history.replaceState(null, "", window.location.pathname);
    return hash;
  }
  return getPendingInvite();
}
