import { describe, expect, it } from "vitest";

import { MAX_UPLOAD_BYTES, validateFile } from "@/components/documents/upload-dialog";

function fakeFile(name: string, size: number): File {
  const file = new File(["x"], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { value: size });
  return file;
}

describe("validateFile", () => {
  it("menerima PDF dalam batas ukuran", () => {
    expect(validateFile(fakeFile("sop.PDF", 1000))).toBeNull();
  });
  it("menolak ekstensi lain, file kosong, dan file terlalu besar", () => {
    expect(validateFile(fakeFile("a.docx", 10))).toMatch(/PDF/);
    expect(validateFile(fakeFile("a.pdf", 0))).toMatch(/kosong/);
    expect(validateFile(fakeFile("a.pdf", MAX_UPLOAD_BYTES + 1))).toMatch(/20 MB/);
  });
});
