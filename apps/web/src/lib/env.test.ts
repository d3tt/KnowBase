import { describe, expect, it } from "vitest";

import { parsePublicEnv } from "@/lib/env";

describe("parsePublicEnv", () => {
  it("memakai default localhost bila API URL kosong", () => {
    expect(parsePublicEnv({ NEXT_PUBLIC_API_URL: "" }).NEXT_PUBLIC_API_URL).toBe(
      "http://localhost:8000",
    );
  });

  it("menolak URL yang tidak valid", () => {
    expect(() => parsePublicEnv({ NEXT_PUBLIC_API_URL: "bukan-url" })).toThrow(
      /environment frontend tidak valid/,
    );
  });
});
