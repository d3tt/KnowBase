import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, apiFetch } from "@/lib/api-client";

const base = "http://api.test";

afterEach(() => vi.unstubAllGlobals());

describe("apiFetch", () => {
  it("mengembalikan JSON saat sukses dan mengirim Bearer token", async () => {
    const fetchMock = vi.fn().mockResolvedValue(Response.json({ ok: true }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiFetch("/x", { baseUrl: base, accessToken: "tkn" })).resolves.toEqual({
      ok: true,
    });
    const [, init] = fetchMock.mock.calls[0];
    expect(new Headers(init.headers).get("Authorization")).toBe("Bearer tkn");
  });

  it("mengubah error backend menjadi ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          Response.json(
            { error: { code: "not_found", message: "Tidak ada", request_id: "r1" } },
            { status: 404 },
          ),
        ),
    );

    const err = await apiFetch("/x", { baseUrl: base }).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 404, code: "not_found", requestId: "r1" });
  });

  it("melaporkan network_error saat server tidak bisa dihubungi", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    await expect(apiFetch("/x", { baseUrl: base })).rejects.toMatchObject({
      code: "network_error",
    });
  });
});
