import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const replace = vi.fn();
const signInWithPassword = vi.fn();

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));
vi.mock("@/lib/supabase", () => ({
  getSupabase: () => ({ auth: { signInWithPassword } }),
}));

import { LoginForm } from "@/components/auth/login-form";

function fill(email: string, password: string) {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: email } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: "Masuk" }));
}

describe("LoginForm", () => {
  beforeEach(() => {
    replace.mockReset();
    signInWithPassword.mockReset();
  });

  it("menampilkan error validasi tanpa memanggil Supabase", async () => {
    render(<LoginForm />);
    fill("bukan-email", "");
    expect(await screen.findByText("Masukkan alamat email yang valid.")).toBeInTheDocument();
    expect(signInWithPassword).not.toHaveBeenCalled();
  });

  it("login sukses mengarahkan ke dashboard", async () => {
    signInWithPassword.mockResolvedValue({ error: null });
    render(<LoginForm />);
    fill("budi@contoh.id", "rahasia123");
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/dashboard"));
    expect(signInWithPassword).toHaveBeenCalledWith({
      email: "budi@contoh.id",
      password: "rahasia123",
    });
  });

  it("menampilkan pesan Indonesia saat password salah", async () => {
    signInWithPassword.mockResolvedValue({ error: { code: "invalid_credentials", message: "x" } });
    render(<LoginForm />);
    fill("budi@contoh.id", "salah");
    expect(await screen.findByText("Email atau password salah.")).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });
});
