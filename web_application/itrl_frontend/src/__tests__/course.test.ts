import { describe, expect, it } from "vitest";
import { chapters, findExample, findPage, OLD_LESSON_IDS, readingOrder, sources, tryItUrl } from "../data/course";

const blocks = chapters.flatMap((c) => c.pages.flatMap((p) => p.blocks.map((b) => ({ c, p, b }))));

describe("tutorial content", () => {
  it("has long, W3Schools-style chapters", () => {
    expect(chapters.length).toBeGreaterThanOrEqual(13);
    for (const c of chapters) expect(c.pages.length).toBeGreaterThanOrEqual(3);
  });
  it("has unique chapter/page ids", () => {
    const ids = readingOrder.map((r) => `${r.chapter.id}/${r.page.id}`);
    expect(new Set(ids).size).toBe(ids.length);
  });
  it("every example has output and opens in Practice via Try it Yourself", () => {
    const ex = blocks.filter((x) => x.b.type === "example");
    const ids = ex.map((x) => (x.b as { exId: string }).exId);
    expect(new Set(ids).size).toBe(ids.length);
    for (const { c, b } of ex) {
      if (b.type !== "example") continue;
      expect(b.output.length).toBeGreaterThan(0);
      const url = tryItUrl(c, b.exId);
      expect(url).toMatch(/^\/question\/[1-6]\?ex=/);
      expect(findExample(decodeURIComponent(url.split("ex=")[1]))?.example.code).toBe(b.code);
    }
  });
  it("every exercise has exactly one blank and an answer", () => {
    for (const { b } of blocks) {
      if (b.type !== "exercise") continue;
      expect(b.code.split("____").length).toBe(2);
      expect(b.answers.length).toBeGreaterThan(0);
    }
  });
  it("every mistake shows the real error", () => {
    for (const { b } of blocks) if (b.type === "mistake") expect(b.error).toMatch(/Error|Exception/);
  });
  it("cites only known sources", () => {
    for (const c of chapters) for (const s of c.sources) expect(sources[s.id]).toBeDefined();
  });
  it("keeps old lesson links working", () => {
    for (const [c, p] of Object.values(OLD_LESSON_IDS)) expect(findPage(c, p)?.page.id).toBe(p);
  });
  it("Try-it answers: Kannada steps only use lines from the example's own code", () => {
    let withSteps = 0;
    for (const { b } of blocks) {
      if (b.type !== "example" || b.algo.length === 0) continue;
      withSteps++;
      const lines = new Set(b.code.split("\n").map((l) => l.replace(/\s+#.*$/, "").trim()));
      for (const s of b.algo) for (const l of s.code.split("\n")) expect(lines.has(l.trim()), `${b.exId}: ${l}`).toBe(true);
    }
    expect(withSteps).toBeGreaterThanOrEqual(110);
  });
  it("ignores unknown example ids", () => {
    expect(findExample("nope.nope.1")).toBeNull();
    expect(findExample(null)).toBeNull();
  });
});
