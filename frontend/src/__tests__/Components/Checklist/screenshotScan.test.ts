// Third Party
import { describe, expect, it } from "vitest";

// AA Onboarding
import {
  editDistance,
  hasGsfHeader,
  matchScreenshot,
  normalize,
  type OcrLine,
  type OcrResult,
} from "@/Components/Checklist/screenshotScan";

/** One OCR line: words with their left edge, all on the same row. */
const line = (y: number, words: [string, number][]): OcrLine => ({
  bbox: { x0: words[0][1], y0: y, x1: words[words.length - 1][1] + 60, y1: y + 16 },
  words: words.map(([text, x]) => ({ text, bbox: { x0: x, y0: y, x1: x + 50, y1: y + 16 } })),
});

const header = line(20, [["GSF", 16], ["Auth", 60], ["CHARACTERS", 120]]);

/** A page of the GSF Auth: names in three columns, the status below each name. */
const page = (rows: OcrLine[]): OcrResult => ({ lines: [header, ...rows], height: 1200 });

const characters = [
  { character_id: 1, character_name: "Alpha Pilot" },
  { character_id: 2, character_name: "Charlie Miner" },
  { character_id: 3, character_name: "Garthd" },
  { character_id: 4, character_name: "Gerthd" },
  { character_id: 5, character_name: "Delta Hauler" },
];

describe("normalize", () => {
  it("should map look-alike characters to one", () => {
    expect(normalize("‘Czarnoskory")).toBe(normalize("Czamoskory"));
    expect(normalize("Hell RiderZ")).toBe("hellrlderz");
    expect(normalize("G0rth|d")).toBe("gorthld");
  });
});

describe("editDistance", () => {
  it("should count changes and stop above the maximum", () => {
    expect(editDistance("pilot", "pilot")).toBe(0);
    expect(editDistance("pilot", "pllot")).toBe(1);
    expect(editDistance("pilot", "pi")).toBe(2);
    expect(editDistance("abcdef", "uvwxyz")).toBe(2);
  });
});

describe("hasGsfHeader", () => {
  it("should only accept GSF Auth at the top", () => {
    expect(hasGsfHeader(page([]))).toBe(true);
    expect(hasGsfHeader({ lines: [line(900, [["GSF", 16], ["Auth", 60]])], height: 1200 })).toBe(false);
    expect(hasGsfHeader({ lines: [], height: 1200 })).toBe(false);
  });
});

describe("matchScreenshot", () => {
  it("should find names with OK below in every column", () => {
    const result = matchScreenshot(
      page([
        line(300, [["Alpha", 92], ["Pilot", 150], ["Charlie", 391], ["Miner", 450], ["Garthd", 695]]),
        line(323, [["ok", 92], ["ok", 391], ["ok", 695]]),
      ]),
      characters,
    );

    expect(result).toEqual({ isGsfAuth: true, foundIds: [1, 2, 3] });
  });

  it("should not count a name without OK below", () => {
    const result = matchScreenshot(
      page([
        line(300, [["Alpha", 92], ["Pilot", 150], ["Delta", 391], ["Hauler", 450]]),
        line(323, [["ok", 92], ["Pending", 391]]),
      ]),
      characters,
    );

    expect(result.foundIds).toEqual([1]);
  });

  it("should allow one wrong character only for names without a close alt", () => {
    const result = matchScreenshot(
      page([
        line(300, [["Alpha", 92], ["Pi1ot", 150], ["Gerthe", 391]]),
        line(323, [["ok", 92], ["ok", 391]]),
      ]),
      characters,
    );

    // "Gerthe" is one character away from Gerthd, but Garthd is close to Gerthd as well
    expect(result.foundIds).toEqual([1]);
  });

  it("should not tick a close alt for the other", () => {
    const result = matchScreenshot(
      page([line(300, [["Garthd", 92]]), line(323, [["ok", 92]])]),
      characters,
    );

    expect(result.foundIds).toEqual([3]);
  });

  it("should reject a screenshot without GSF Auth", () => {
    const result = matchScreenshot(
      { lines: [line(300, [["Alpha", 92], ["Pilot", 150]]), line(323, [["ok", 92]])], height: 1200 },
      characters,
    );

    expect(result).toEqual({ isGsfAuth: false, foundIds: [] });
  });
});
