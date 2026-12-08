/*
 * Scan a screenshot of the characters page of the GSF Auth (Goonfleet).
 *
 * The text recognition (Tesseract.js) runs in the browser, the image never leaves it. Its
 * files are shipped with the app (`react/tesseract/`, see vite.config.ts) and only loaded
 * with the first scan. A character counts as registered when its name is on the page and
 * the status "OK" stands right below the name.
 */

export interface OcrBox {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

export interface OcrWord {
  text: string;
  bbox: OcrBox;
}

export interface OcrLine {
  words: OcrWord[];
  bbox: OcrBox;
}

export interface OcrResult {
  lines: OcrLine[];
  /** Height of the scanned image in pixels. */
  height: number;
}

export interface ScanCharacter {
  character_id: number;
  character_name: string;
}

export interface ScanResult {
  /** "GSF Auth" was found at the top of the screenshot. */
  isGsfAuth: boolean;
  /** Characters whose name has the status "OK" below it. */
  foundIds: number[];
}

/** The header must be in the upper part of the screenshot. */
const HEADER_AREA = 0.25;
/** Names from this length may have one wrong character. */
const FUZZY_MIN_LENGTH = 5;

/**
 * Normalize a text for the comparison: lower case, only letters and digits, and the
 * characters Tesseract often mixes up mapped to one (0/o, 1/i/l/|, rn/m, vv/w).
 */
export const normalize = (text: string): string =>
  text
    .toLowerCase()
    .replace(/[|1i]/g, "l")
    .replace(/0/g, "o")
    .replace(/[^a-z0-9]/g, "")
    .replace(/rn/g, "m")
    .replace(/vv/g, "w");

/** Levenshtein distance, stops early above `max`. */
export const editDistance = (a: string, b: string, max = 1): number => {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let previous = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const current = [i];
    let rowMin = i;
    for (let j = 1; j <= b.length; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      current[j] = Math.min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost);
      rowMin = Math.min(rowMin, current[j]);
    }
    if (rowMin > max) return max + 1;
    previous = current;
  }
  return previous[b.length];
};

/** Only letters and digits in lower case, without mapping look-alike characters. */
const strict = (text: string): string => text.toLowerCase().replace(/[^a-z0-9]/g, "");

/**
 * Does the read text stand for the name?
 *
 * The exact name always counts. Look-alike characters and one wrong character only count
 * when no other character of the member is that close (e.g. alts named Garthd and Gerthd),
 * otherwise one alt could tick the other.
 */
const sameName = (read: string, name: string, tolerant: boolean): boolean => {
  if (strict(read) === strict(name)) return true;
  if (!tolerant) return false;
  const a = normalize(read);
  const b = normalize(name);
  return a === b || (b.length >= FUZZY_MIN_LENGTH && editDistance(a, b) <= 1);
};

/** Names close to another name of the member are only matched exactly. */
const isTolerant = (name: string, others: string[]): boolean =>
  others.every((other) => other === name || editDistance(normalize(other), normalize(name), 2) > 2);

/** Is "GSF Auth" in the upper part of the screenshot? */
export const hasGsfHeader = ({ lines, height }: OcrResult): boolean =>
  lines.some(
    (line) => line.bbox.y0 <= height * HEADER_AREA && normalize(line.words.map((w) => w.text).join("")).includes("gsfauth"),
  );

/** Boxes of all places where the name stands, as the box of its first word and its last word. */
const findName = (lines: OcrLine[], name: string, tolerant: boolean): OcrBox[] => {
  const wordCount = name.trim().split(/\s+/).length;
  const boxes: OcrBox[] = [];
  if (!strict(name)) return boxes;
  for (const line of lines) {
    for (let start = 0; start + wordCount <= line.words.length; start++) {
      const words = line.words.slice(start, start + wordCount);
      if (sameName(words.map((w) => w.text).join(""), name, tolerant)) {
        const first = words[0].bbox;
        const last = words[words.length - 1].bbox;
        boxes.push({ x0: first.x0, y0: Math.min(first.y0, last.y0), x1: last.x1, y1: Math.max(first.y1, last.y1) });
      }
    }
  }
  return boxes;
};

/** Is there an "OK" right below the name (same column, within two line heights)? */
const hasOkBelow = (lines: OcrLine[], name: OcrBox): boolean => {
  const lineHeight = Math.max(name.y1 - name.y0, 1);
  return lines.some((line) =>
    line.words.some(
      (word) =>
        normalize(word.text) === "ok" &&
        word.bbox.y0 >= name.y1 - lineHeight / 2 &&
        word.bbox.y0 <= name.y1 + lineHeight * 2 &&
        Math.abs(word.bbox.x0 - name.x0) <= lineHeight * 2,
    ),
  );
};

/** Match the recognized text against the characters of the member. */
export const matchScreenshot = (ocr: OcrResult, characters: ScanCharacter[]): ScanResult => {
  if (!hasGsfHeader(ocr)) {
    return { isGsfAuth: false, foundIds: [] };
  }
  const names = characters.map((character) => character.character_name);
  const foundIds = characters
    .filter((character) =>
      findName(ocr.lines, character.character_name, isTolerant(character.character_name, names)).some((box) =>
        hasOkBelow(ocr.lines, box),
      ),
    )
    .map((character) => character.character_id);
  return { isGsfAuth: true, foundIds };
};

/** Base URL of the Tesseract files, next to the JS chunks of the app (`react/js/` → `react/tesseract/`). */
const tesseractBase = (): string => new URL(/* @vite-ignore */ "../tesseract/", import.meta.url).href;

/** Read the text of an image with Tesseract.js, loaded on first use. */
export const recognizeScreenshot = async (image: Blob): Promise<OcrResult> => {
  const { createWorker } = await import("tesseract.js");
  const base = tesseractBase();
  const worker = await createWorker("eng", 1, {
    workerPath: `${base}worker.min.js`,
    corePath: base,
    langPath: base,
    gzip: true,
  });
  try {
    const { data } = await worker.recognize(image, {}, { blocks: true });
    const lines: OcrLine[] = (data.blocks ?? []).flatMap((block) =>
      block.paragraphs.flatMap((paragraph) =>
        paragraph.lines.map((line) => ({
          bbox: line.bbox,
          words: line.words.map((word) => ({ text: word.text, bbox: word.bbox })),
        })),
      ),
    );
    const height = lines.reduce((max, line) => Math.max(max, line.bbox.y1), 0);
    const bitmap = typeof createImageBitmap === "function" ? await createImageBitmap(image).catch(() => null) : null;
    return { lines, height: bitmap?.height ?? height };
  } finally {
    await worker.terminate();
  }
};
