/*
 * Scan a screenshot of another auth: the characters page of the GSF Auth (Goonfleet) or
 * the Character Audit of the SIGMA Auth.
 *
 * The text recognition (Tesseract.js) runs in the browser, the image never leaves it. Its
 * files are shipped with the app (`react/tesseract/`, see vite.config.ts) and only loaded
 * with the first scan.
 * - GSF Auth: a character counts when its name is on the page and the status "OK" stands
 *   right below the name.
 * - SIGMA Auth: a character counts when its name is on the page with a green border on its
 *   left (active in Character Audit); a red border (not active) never counts.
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

/** RGB color of a pixel, or null outside of the image. */
export type PixelReader = (x: number, y: number) => [number, number, number] | null;

export interface OcrResult {
  lines: OcrLine[];
  /** Height of the scanned image in pixels. */
  height: number;
  /** Colors of the scanned image, needed for the SIGMA Auth. */
  pixel?: PixelReader;
}

/** The auth the screenshot comes from. */
export type ScanKind = "gsf" | "sigma";

/** Steps that are ticked with a screenshot, and the auth the screenshot comes from. */
export const SCAN_KINDS: Record<string, ScanKind> = { sigma_charlink: "sigma", goonfleet: "gsf" };

export interface ScanCharacter {
  character_id: number;
  character_name: string;
}

export interface ScanResult {
  /** The header of the auth ("GSF Auth", "Sigma Grindset") was found at the top. */
  isAuthPage: boolean;
  /** Characters found as registered (GSF: "OK" below, SIGMA: green border). */
  foundIds: number[];
}

/** The header must be in the upper part of the screenshot. */
const HEADER_AREA = 0.25;
/** Names from this length may have one wrong character (a similar letter, or one missing or extra). */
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

/**
 * Letters Tesseract mixes up, after `normalize`. A wrong letter in a name only counts when it
 * is one of these, so "Geulhur" stands for Geuthur, but "Garthd" never for Glrthd.
 */
const SIMILAR_LETTERS = ["ltfj", "oce", "un", "hb", "gq", "s5", "z2", "b8", "vy"];

/** Can Tesseract have read one letter as the other? */
export const similarLetters = (a: string, b: string): boolean =>
  a === b || SIMILAR_LETTERS.some((group) => group.includes(a) && group.includes(b));

/**
 * Levenshtein distance, stops early above `max`. With `onlySimilar`, a wrong letter costs
 * `max + 1` unless Tesseract can mix the two up; missing or extra letters cost 1.
 */
export const editDistance = (a: string, b: string, max = 1, onlySimilar = false): number => {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let previous = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const current = [i];
    let rowMin = i;
    for (let j = 1; j <= b.length; j++) {
      const same = a[i - 1] === b[j - 1];
      const cost = same ? 0 : onlySimilar && !similarLetters(a[i - 1], b[j - 1]) ? max + 1 : 1;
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
  return a === b || (b.length >= FUZZY_MIN_LENGTH && editDistance(a, b, 1, true) <= 1);
};

/** Names close to another name of the member are only matched exactly. */
const isTolerant = (name: string, others: string[]): boolean =>
  others.every((other) => other === name || editDistance(normalize(other), normalize(name), 2) > 2);

/** Text of the header of each auth, it must be in the upper part of the screenshot. */
const HEADERS: Record<ScanKind, string> = { gsf: "GSF Auth", sigma: "Sigma Grindset" };

/** Is the header of the auth in the upper part of the screenshot? */
export const hasHeader = ({ lines, height }: OcrResult, kind: ScanKind = "gsf"): boolean =>
  lines.some(
    (line) =>
      line.bbox.y0 <= height * HEADER_AREA &&
      normalize(line.words.map((w) => w.text).join("")).includes(normalize(HEADERS[kind])),
  );

/** Is "GSF Auth" in the upper part of the screenshot? */
export const hasGsfHeader = (ocr: OcrResult): boolean => hasHeader(ocr, "gsf");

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

type BorderColor = "green" | "red";

/** Green (teal) or red, or null for grey, white, dark and mixed colors. */
export const colorOf = ([r, g, b]: [number, number, number]): BorderColor | null => {
  if (g >= 120 && g - r >= 60 && g >= b) return "green";
  if (r >= 150 && r - g >= 70 && r - b >= 50) return "red";
  return null;
};

/**
 * Color of the border on the left of a name in the Character Audit of the SIGMA Auth.
 *
 * Looks left of the name, within two line heights, for the first colored column; it only
 * counts when it has the same color at the middle and near the top and the bottom of the
 * name, so a colored portrait next to a name is not taken for a border.
 */
export const borderColor = (pixel: PixelReader, name: OcrBox): BorderColor | null => {
  const lineHeight = Math.max(name.y1 - name.y0, 1);
  const middle = Math.round((name.y0 + name.y1) / 2);
  const rows = [middle, Math.round(name.y0 + lineHeight * 0.15), Math.round(name.y1 - lineHeight * 0.15)];
  for (let x = Math.round(name.x0) - 1; x >= Math.max(0, name.x0 - lineHeight * 2); x--) {
    const middleRgb = pixel(x, middle);
    const color = middleRgb && colorOf(middleRgb);
    if (!color) continue;
    // The border is a few pixels wide, allow one column of anti-aliasing
    const sameColumn = (column: number) =>
      rows.every((y) => {
        const rgb = pixel(column, y);
        return rgb !== null && colorOf(rgb) === color;
      });
    return sameColumn(x) || sameColumn(x - 1) ? color : null;
  }
  return null;
};

/** Is the name of a GSF character registered: "OK" below one of its places? */
const gsfFound = (ocr: OcrResult, boxes: OcrBox[]) => boxes.some((box) => hasOkBelow(ocr.lines, box));

/** Is the name of a SIGMA character active: a green border at one place and no red one? */
const sigmaFound = (ocr: OcrResult, boxes: OcrBox[]) => {
  if (!ocr.pixel) return false;
  const pixel = ocr.pixel;
  const colors = boxes.map((box) => borderColor(pixel, box));
  return colors.includes("green") && !colors.includes("red");
};

/** Match the recognized text against the characters of the member. */
export const matchScreenshot = (ocr: OcrResult, characters: ScanCharacter[], kind: ScanKind = "gsf"): ScanResult => {
  if (!hasHeader(ocr, kind)) {
    return { isAuthPage: false, foundIds: [] };
  }
  const found = kind === "sigma" ? sigmaFound : gsfFound;
  const names = characters.map((character) => character.character_name);
  const foundIds = characters
    .filter((character) =>
      found(ocr, findName(ocr.lines, character.character_name, isTolerant(character.character_name, names))),
    )
    .map((character) => character.character_id);
  return { isAuthPage: true, foundIds };
};

/** Base URL of the Tesseract files, next to the JS chunks of the app (`react/js/` → `react/tesseract/`). */
const tesseractBase = (): string => new URL(/* @vite-ignore */ "../tesseract/", import.meta.url).href;

/**
 * Tesseract reads best when the text is about 20 to 30 pixels high. Screenshots differ in
 * resolution and zoom, so they are read at twice their size first; when the words are still
 * small (median below `MIN_WORD_HEIGHT`), they are read again at the size that gives
 * `WORD_HEIGHT`. Images are never larger than `MAX_SIZE`.
 */
const FIRST_SCALE = 2;
const MAX_SCALE = 4;
const MIN_WORD_HEIGHT = 20;
const WORD_HEIGHT = 26;
const MAX_SIZE = 8192;

interface ScaledImage {
  canvas: HTMLCanvasElement;
  pixel: PixelReader;
}

/** Draw the image enlarged on a canvas and read its colors, null when the browser can not. */
const scaleImage = (bitmap: ImageBitmap, wanted: number): ScaledImage | null => {
  const scale = Math.max(1, Math.min(wanted, MAX_SIZE / Math.max(bitmap.width, bitmap.height)));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  const context = canvas.getContext("2d", { willReadFrequently: true });
  if (!context) return null;
  context.imageSmoothingQuality = "high";
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  const { width, height } = canvas;
  const { data } = context.getImageData(0, 0, width, height);
  return {
    canvas,
    pixel: (x, y) => {
      if (x < 0 || y < 0 || x >= width || y >= height) return null;
      const i = (Math.floor(y) * width + Math.floor(x)) * 4;
      return [data[i], data[i + 1], data[i + 2]];
    },
  };
};

/** Median height of the words with at least three letters, null without such words. */
export const medianWordHeight = (lines: OcrLine[]): number | null => {
  const heights = lines
    .flatMap((line) => line.words)
    .filter((word) => /[a-z]{3,}/i.test(word.text))
    .map((word) => word.bbox.y1 - word.bbox.y0)
    .sort((a, b) => a - b);
  return heights.length > 0 ? heights[Math.floor(heights.length / 2)] : null;
};

/** Scale for a second reading when the words are too small, null when the first one is fine. */
export const rescaleFor = (lines: OcrLine[], scale: number): number | null => {
  const height = medianWordHeight(lines);
  if (height === null || height >= MIN_WORD_HEIGHT || scale >= MAX_SCALE) return null;
  return Math.min(MAX_SCALE, (scale * WORD_HEIGHT) / height);
};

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
    const read = async (source: HTMLCanvasElement | Blob): Promise<OcrLine[]> => {
      const { data } = await worker.recognize(source, {}, { blocks: true });
      return (data.blocks ?? []).flatMap((block) =>
        block.paragraphs.flatMap((paragraph) =>
          paragraph.lines.map((line) => ({
            bbox: line.bbox,
            words: line.words.map((word) => ({ text: word.text, bbox: word.bbox })),
          })),
        ),
      );
    };
    const bitmap = typeof createImageBitmap === "function" ? await createImageBitmap(image).catch(() => null) : null;
    let scaled = bitmap ? scaleImage(bitmap, FIRST_SCALE) : null;
    let lines = await read(scaled?.canvas ?? image);
    const rescale = bitmap && scaled ? rescaleFor(lines, scaled.canvas.width / bitmap.width) : null;
    if (bitmap && rescale) {
      const larger = scaleImage(bitmap, rescale);
      if (larger) {
        scaled = larger;
        lines = await read(larger.canvas);
      }
    }
    const height = lines.reduce((max, line) => Math.max(max, line.bbox.y1), 0);
    return { lines, height: scaled?.canvas.height ?? height, pixel: scaled?.pixel };
  } finally {
    await worker.terminate();
  }
};
