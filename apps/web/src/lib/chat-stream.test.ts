import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "@/lib/api-client";
import { streamChat } from "@/lib/chat-stream";

afterEach(() => vi.unstubAllGlobals());

function sseResponse(body: string) {
  return new Response(body, { headers: { "Content-Type": "text/event-stream" } });
}

describe("streamChat", () => {
  it("mengirim token & body lalu menghasilkan event terurut", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        sseResponse(
          'event: meta\ndata: {"conversation_id":"c1","user_message_id":"u1","conversation":{"id":"c1"}}\n\n' +
            'event: delta\ndata: {"text":"Cuti "}\n\n' +
            'event: delta\ndata: {"text":"14 hari [1]"}\n\n' +
            'event: done\ndata: {"message":{"id":"m1","content":"Cuti 14 hari [1]","citations":[]}}\n\n',
        ),
      );
    vi.stubGlobal("fetch", fetchMock);

    const events = [];
    for await (const e of streamChat({ orgId: "o1", question: "Cuti?", accessToken: "tkn" })) {
      events.push(e);
    }
    expect(events.map((e) => e.type)).toEqual(["meta", "delta", "delta", "done"]);
    const [url, init] = fetchMock.mock.calls[0];
    expect(String(url)).toMatch(/\/orgs\/o1\/chat$/);
    expect(new Headers(init.headers).get("Authorization")).toBe("Bearer tkn");
    expect(JSON.parse(init.body)).toEqual({
      question: "Cuti?",
      conversation_id: null,
      collection_id: null,
    });
  });

  it("mengubah respons error (mis. rate limit) menjadi ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          Response.json(
            { error: { code: "rate_limited", message: "Terlalu banyak permintaan." } },
            { status: 429 },
          ),
        ),
    );
    const run = async () => {
      for await (const _ of streamChat({ orgId: "o1", question: "x", accessToken: null })) {
        void _;
      }
    };
    await expect(run()).rejects.toMatchObject({ status: 429, code: "rate_limited" });
    await expect(run()).rejects.toBeInstanceOf(ApiError);
  });
});
