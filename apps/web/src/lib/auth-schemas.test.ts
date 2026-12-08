import { describe, expect, it } from "vitest";

import { authErrorMessage } from "@/lib/auth-errors";
import { loginSchema, safeNextPath, signupSchema } from "@/lib/auth-schemas";

describe("safeNextPath (mencegah open redirect)", () => {
  it.each([
    [null, "/dashboard"],
    ["/documents", "/documents"],
    ["https://evil.example", "/dashboard"],
    ["//evil.example", "/dashboard"],
    ["/\\evil.example", "/dashboard"],
  ])("%s -> %s", (input, expected) => {
    expect(safeNextPath(input)).toBe(expected);
  });
});

describe("signupSchema", () => {
  const valid = {
    fullName: "Budi Santoso",
    email: "budi@contoh.id",
    password: "rahasia123",
    confirmPassword: "rahasia123",
  };

  it("menerima data valid", () => {
    expect(signupSchema.safeParse(valid).success).toBe(true);
  });

  it("menolak password tanpa angka dan konfirmasi berbeda", () => {
    const r1 = signupSchema.safeParse({
      ...valid,
      password: "hanyahuruf",
      confirmPassword: "hanyahuruf",
    });
    expect(r1.success).toBe(false);
    const r2 = signupSchema.safeParse({ ...valid, confirmPassword: "lain12345" });
    expect(r2.error?.issues[0]?.path).toEqual(["confirmPassword"]);
  });

  it("login wajib email valid", () => {
    expect(loginSchema.safeParse({ email: "x", password: "a" }).success).toBe(false);
  });
});

describe("authErrorMessage", () => {
  it("menerjemahkan error umum Supabase", () => {
    expect(authErrorMessage({ code: "invalid_credentials" })).toBe("Email atau password salah.");
    expect(authErrorMessage({ message: "Email not confirmed" })).toMatch(/belum dikonfirmasi/);
    expect(authErrorMessage({ message: "something odd" })).toMatch(/coba lagi/i);
  });
});
