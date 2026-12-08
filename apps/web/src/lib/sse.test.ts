import { describe, expect, it } from "vitest";

import { readSse } from "@/lib/sse";

function streamOf(chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream({
    start(controller) {
      for (const c of chunks) controller.enqueue(encoder.encode(c));
      controller.close();
    },
  });
}

async function collect(chunks: string[]) {
  const out = [];
  for await (const e of readSse(streamOf(chunks))) out.push(e);
  return out;
}

describe("readSse", () => {
  it("membaca event yang terpotong di tengah-tengah chunk jaringan", async () => {
    const events = await collect([
      'event: meta\ndata: {"a":',
      "1}\n\nevent: delta\nda",
      'ta: {"text":"Halo"}\n\n',
    ]);
    expect(events).toEqual([
      { event: "meta", data: '{"a":1}' },
      { event: "delta", data: '{"text":"Halo"}' },
    ]);
  });

  it("mendukung CRLF, komentar, dan event terakhir tanpa baris kosong", async () => {
    const events = await collect([": ping\r\n\r\nevent: done\r\ndata: x\r\n\r\n", "data: y"]);
    expect(events).toEqual([
      { event: "done", data: "x" },
      { event: "message", data: "y" },
    ]);
  });

  it("menangani karakter multi-byte yang terbelah", async () => {
    const bytes = new TextEncoder().encode('event: delta\ndata: {"text":"café ✓"}\n\n');
    const stream = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(bytes.slice(0, 30));
        controller.enqueue(bytes.slice(30));
        controller.close();
      },
    });
    const out = [];
    for await (const e of readSse(stream)) out.push(e);
    expect(JSON.parse(out[0].data).text).toBe("café ✓");
  });
});
