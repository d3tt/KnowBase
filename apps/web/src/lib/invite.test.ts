import { afterEach, describe, expect, it, vi } from "vitest";

import {
  clearPendingInvite,
  getPendingInvite,
  inviteUrl,
  savePendingInvite,
  takeInviteTokenFromUrl,
} from "@/lib/invite";

const TOKEN = "abcDEF123_-abcDEF123_-abcDEF123";

afterEach(() => {
  clearPendingInvite();
  window.history.replaceState(null, "", "/");
  vi.useRealTimers();
});

describe("undangan", () => {
  it("menaruh token di hash URL (tidak terkirim ke server)", () => {
    expect(inviteUrl("https://kb.example", TOKEN)).toBe(`https://kb.example/invite#${TOKEN}`);
  });

  it("mengambil token dari hash, menyimpannya, dan menghapusnya dari address bar", () => {
    window.history.replaceState(null, "", `/invite#${TOKEN}`);
    expect(takeInviteTokenFromUrl()).toBe(TOKEN);
    expect(window.location.hash).toBe("");
    expect(getPendingInvite()).toBe(TOKEN);
    // kunjungan berikutnya (setelah login) tanpa hash tetap menemukan token
    expect(takeInviteTokenFromUrl()).toBe(TOKEN);
  });

  it("mengabaikan hash yang bukan token", () => {
    window.history.replaceState(null, "", "/invite#<script>");
    expect(takeInviteTokenFromUrl()).toBeNull();
  });

  it("token tersimpan kedaluwarsa setelah 7 hari", () => {
    vi.useFakeTimers();
    savePendingInvite(TOKEN);
    vi.advanceTimersByTime(8 * 24 * 60 * 60 * 1000);
    expect(getPendingInvite()).toBeNull();
  });
});
