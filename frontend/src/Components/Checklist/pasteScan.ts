// AA Onboarding
import {
  type OcrResult,
  SCAN_KINDS,
  type ScanKind,
  hasHeader,
  recognizeScreenshot,
} from "@/Components/Checklist/screenshotScan";

/** A screenshot scan on the page that a pasted screenshot can belong to. */
export interface PasteTarget {
  kind: ScanKind;
  /** The pasted screenshot is being read. */
  start: () => void;
  /** The screenshot shows the page of this scan. */
  scan: (ocr: OcrResult) => Promise<void>;
  /** The screenshot belongs to another scan: back to the previous state. */
  skip: () => void;
  /**
   * The screenshot could not be read or no scan on the page needs it (only the first scan
   * shows it); `otherPage` when it shows the page of a step that is already done.
   */
  fail: (error?: unknown, otherPage?: boolean) => void;
}

const targets: PasteTarget[] = [];

const dispatch = async (image: Blob, current: PasteTarget[]) => {
  current.forEach((target) => target.start());
  let ocr: OcrResult;
  try {
    ocr = await recognizeScreenshot(image);
  } catch (error) {
    current.forEach((target, index) => (index === 0 ? target.fail(error) : target.skip()));
    return;
  }
  const matching = current.filter((target) => hasHeader(ocr, target.kind));
  if (matching.length === 0) {
    // E.g. a GSF screenshot after the Goonfleet step is done: its scan is gone
    const otherPage = Object.values(SCAN_KINDS).some((kind) => hasHeader(ocr, kind));
    current.forEach((target, index) => (index === 0 ? target.fail(undefined, otherPage) : target.skip()));
    return;
  }
  current.filter((target) => !matching.includes(target)).forEach((target) => target.skip());
  for (const target of matching) {
    await target.scan(ocr);
  }
};

/**
 * One paste (Ctrl+V) for all scans on the page: the screenshot is read once and only the
 * scan whose page it shows (SIGMA Auth or GSF Auth) uses it. Without a known page, the
 * first scan shows the error.
 */
const onPaste = (event: ClipboardEvent) => {
  const file = Array.from(event.clipboardData?.files ?? []).find((f) => f.type.startsWith("image/"));
  if (!file || targets.length === 0) return;
  event.preventDefault();
  void dispatch(file, [...targets]);
};

/** Register a scan for pasted screenshots; returns the function to unregister it. */
export const registerPasteTarget = (target: PasteTarget): (() => void) => {
  targets.push(target);
  if (targets.length === 1) document.addEventListener("paste", onPaste);
  return () => {
    const index = targets.indexOf(target);
    if (index >= 0) targets.splice(index, 1);
    if (targets.length === 0) document.removeEventListener("paste", onPaste);
  };
};
