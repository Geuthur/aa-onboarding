// Third Party
import { describe, expect, it } from "vitest";

// AA Onboarding
import {
  borderColor,
  colorOf,
  editDistance,
  hasGsfHeader,
  matchScreenshot,
  normalize,
  type OcrLine,
  rescaleFor,
  similarLetters,
  type OcrResult,
  type PixelReader,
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

describe("similarLetters", () => {
  it("should only pair letters Tesseract mixes up", () => {
    expect(similarLetters("t", "l")).toBe(true);
    expect(similarLetters("u", "n")).toBe(true);
    expect(similarLetters("a", "l")).toBe(false);
    expect(similarLetters("e", "l")).toBe(false);
  });

  it("should only allow similar wrong letters in editDistance", () => {
    expect(editDistance("geulhur", "geuthur", 1, true)).toBe(1);
    expect(editDistance("garthd", "glrthd", 1, true)).toBe(2);
    expect(editDistance("geuthr", "geuthur", 1, true)).toBe(1);
  });
});

describe("rescaleFor", () => {
  const words = (height: number): OcrLine[] => [
    { bbox: { x0: 0, y0: 0, x1: 100, y1: height }, words: [{ text: "Geuthur", bbox: { x0: 0, y0: 0, x1: 100, y1: height } }] },
  ];

  it("should read small words again at a larger size", () => {
    expect(rescaleFor(words(13), 2)).toBe(4);
    expect(rescaleFor(words(16), 2)).toBeCloseTo(3.25);
  });

  it("should keep words that are large enough or the largest size", () => {
    expect(rescaleFor(words(24), 2)).toBeNull();
    expect(rescaleFor(words(10), 4)).toBeNull();
    expect(rescaleFor([], 2)).toBeNull();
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

    expect(result).toEqual({ isAuthPage: true, foundIds: [1, 2, 3] });
  });

  it("should not take another name with one different letter for a character", () => {
    // Glrthd is not on the page; Garthd and Gerthd belong to someone else
    const result = matchScreenshot(
      page([
        line(300, [["Garthd", 92], ["Gerthd", 391], ["Geulhur", 695]]),
        line(323, [["ok", 92], ["ok", 391], ["ok", 695]]),
      ]),
      [
        { character_id: 1, character_name: "Geuthur" },
        { character_id: 2, character_name: "Glrthd" },
      ],
    );

    expect(result).toEqual({ isAuthPage: true, foundIds: [1] });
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

    expect(result).toEqual({ isAuthPage: false, foundIds: [] });
  });
});

const GREEN: [number, number, number] = [0, 188, 140];
const RED: [number, number, number] = [231, 76, 60];
const WHITE: [number, number, number] = [255, 255, 255];

/** A white image with colored vertical borders: [left x, right x, top y, bottom y, color]. */
const image =
  (borders: [number, number, number, number, [number, number, number]][]): PixelReader =>
  (x, y) => {
    if (x < 0 || y < 0) return null;
    const border = borders.find(([x0, x1, y0, y1]) => x >= x0 && x <= x1 && y >= y0 && y <= y1);
    return border ? border[4] : WHITE;
  };

describe("colorOf", () => {
  it("should tell green, red and neither apart", () => {
    expect(colorOf(GREEN)).toBe("green");
    expect(colorOf([24, 188, 156])).toBe("green");
    expect(colorOf(RED)).toBe("red");
    expect(colorOf(WHITE)).toBeNull();
    expect(colorOf([90, 90, 90])).toBeNull();
  });
});

describe("borderColor", () => {
  const name = { x0: 120, y0: 100, x1: 220, y1: 116 };

  it("should read the border left of the name", () => {
    expect(borderColor(image([[106, 109, 92, 124, GREEN]]), name)).toBe("green");
    expect(borderColor(image([[106, 109, 92, 124, RED]]), name)).toBe("red");
  });

  it("should ignore colors too far away or not over the whole name height", () => {
    expect(borderColor(image([[40, 43, 92, 124, GREEN]]), name)).toBeNull();
    expect(borderColor(image([[106, 109, 106, 110, GREEN]]), name)).toBeNull();
    expect(borderColor(image([]), name)).toBeNull();
  });
});

describe("matchScreenshot sigma", () => {
  const sigmaHeader = line(20, [["sigma", 16], ["grindset", 90], ["2.0", 180]]);
  const badges = line(300, [["Alpha", 120], ["Pilot", 175], ["Charlie", 420], ["Miner", 475], ["Delta", 720], ["Hauler", 775]]);
  // Border 14 px left of each name: Alpha Pilot green, Charlie Miner red, Delta Hauler green
  const pixel = image([
    [104, 107, 292, 324, GREEN],
    [404, 407, 292, 324, RED],
    [704, 707, 292, 324, GREEN],
  ]);

  it("should find characters with a green border", () => {
    const result = matchScreenshot({ lines: [sigmaHeader, badges], height: 1200, pixel }, characters, "sigma");

    expect(result).toEqual({ isAuthPage: true, foundIds: [1, 5] });
  });

  it("should not count a character that also has a red border", () => {
    const again = line(600, [["Alpha", 420], ["Pilot", 475]]);
    const both = image([
      [104, 107, 292, 324, GREEN],
      [404, 407, 592, 624, RED],
    ]);

    const result = matchScreenshot({ lines: [sigmaHeader, badges, again], height: 1200, pixel: both }, characters, "sigma");

    expect(result.foundIds).not.toContain(1);
  });

  it("should reject other pages and screenshots without colors", () => {
    expect(matchScreenshot({ lines: [header, badges], height: 1200, pixel }, characters, "sigma")).toEqual({
      isAuthPage: false,
      foundIds: [],
    });
    expect(matchScreenshot({ lines: [sigmaHeader, badges], height: 1200 }, characters, "sigma").foundIds).toEqual([]);
  });
});
