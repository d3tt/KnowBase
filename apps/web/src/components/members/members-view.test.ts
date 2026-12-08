import { describe, expect, it } from "vitest";

import { canRemove } from "@/components/members/members-view";
import type { Member } from "@/lib/types";

const member = (id: string, role: Member["role"]): Member => ({
  user_id: id,
  email: `${id}@x.id`,
  full_name: id,
  role,
  joined_at: "2026-12-08T00:00:00Z",
});

describe("canRemove (cermin aturan server)", () => {
  it("siapa pun boleh keluar sendiri", () => {
    expect(canRemove({ role: "member", userId: "a" }, member("a", "member"))).toBe(true);
  });
  it("admin hanya boleh mengeluarkan anggota biasa", () => {
    const admin = { role: "admin" as const, userId: "a" };
    expect(canRemove(admin, member("b", "member"))).toBe(true);
    expect(canRemove(admin, member("c", "admin"))).toBe(false);
    expect(canRemove(admin, member("d", "owner"))).toBe(false);
  });
  it("member tidak boleh mengeluarkan orang lain; owner boleh", () => {
    expect(canRemove({ role: "member", userId: "a" }, member("b", "member"))).toBe(false);
    expect(canRemove({ role: "owner", userId: "a" }, member("b", "admin"))).toBe(true);
  });
});
