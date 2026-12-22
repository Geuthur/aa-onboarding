// React
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

// Third Party
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "aa-geuthur-react";
import { ScanSearch } from "lucide-react";
import { Alert, Button, Spinner } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import { checklistQueryKeys, tickCharacters } from "@/Api/calls/checklist";
import type { ChecklistItemSchema } from "@/Api/schema";
import { type PasteTarget, registerPasteTarget } from "@/Components/Checklist/pasteScan";
import { type OcrResult, SCAN_KINDS, matchScreenshot, recognizeScreenshot } from "@/Components/Checklist/screenshotScan";

export interface ScreenshotScanProps {
  /** The SIGMA CharLink or the Goonfleet step with the characters of the member. */
  item: ChecklistItemSchema;
}

type ScanState =
  | { kind: "idle" }
  | { kind: "scanning" }
  | { kind: "error"; message: string }
  | { kind: "done"; found: number; total: number };

/**
 * Scan a screenshot of another auth and tick every character found as registered: the
 * characters page of the GSF Auth (status "OK") or the Character Audit of the SIGMA Auth
 * (green border). The image is only read in the browser; a mentor still confirms.
 */
export const ScreenshotScan = ({ item }: ScreenshotScanProps) => {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<ScanState>({ kind: "idle" });
  const characters = useMemo(() => item.characters ?? [], [item.characters]);
  const kind = SCAN_KINDS[item.step] ?? "gsf";
  const texts =
    kind === "sigma"
      ? {
          wrongPage: t("This is not a screenshot of the Character Audit of the SIGMA Auth."),
          hint: t('Paste (Ctrl+V) or choose a screenshot of the "Account List" in the Character Audit of the SIGMA Auth.'),
          input: t("Screenshot of the SIGMA Auth"),
        }
      : {
          wrongPage: t("This is not a screenshot of the GSF Auth characters page."),
          hint: t("Paste (Ctrl+V) or choose a screenshot of the characters page of the GSF Auth."),
          input: t("Screenshot of the GSF Auth"),
        };

  const { mutateAsync } = useMutation({
    mutationFn: (characterIds: number[]) => tickCharacters(item.step, characterIds),
    onSuccess: (data) => {
      queryClient.setQueryData(checklistQueryKeys.own, data);
      void queryClient.invalidateQueries({ queryKey: queryKeys.Menu });
    },
  });

  const errorMessage = useCallback(
    (error: unknown) => (error instanceof Error ? error.message : t("The screenshot could not be read.")),
    [t],
  );

  // Tick the open characters found on a screenshot that was already read
  const evaluate = useCallback(
    async (ocr: OcrResult) => {
      const result = matchScreenshot(ocr, characters, kind);
      if (!result.isAuthPage) {
        setState({ kind: "error", message: texts.wrongPage });
        return;
      }
      const open = characters
        .filter((character) => !character.done && result.foundIds.includes(character.character_id))
        .map((character) => character.character_id);
      if (open.length > 0) {
        await mutateAsync(open);
      }
      setState({ kind: "done", found: result.foundIds.length, total: characters.length });
    },
    [characters, kind, mutateAsync, texts.wrongPage],
  );

  const scan = useCallback(
    async (image: Blob) => {
      setState({ kind: "scanning" });
      try {
        await evaluate(await recognizeScreenshot(image));
      } catch (error) {
        setState({ kind: "error", message: errorMessage(error) });
      }
    },
    [evaluate, errorMessage],
  );

  // Paste a screenshot anywhere on the page (Ctrl+V): only the scan of its page uses it
  const pasteTarget = useRef<PasteTarget | null>(null);
  const previous = useRef<ScanState>({ kind: "idle" });
  useEffect(() => {
    pasteTarget.current = {
      kind,
      start: () => {
        previous.current = state;
        setState({ kind: "scanning" });
      },
      scan: async (ocr) => {
        try {
          await evaluate(ocr);
        } catch (error) {
          setState({ kind: "error", message: errorMessage(error) });
        }
      },
      skip: () => setState(previous.current),
      fail: (error, otherPage) =>
        setState({
          kind: "error",
          message: error
            ? errorMessage(error)
            : otherPage
              ? t("This screenshot belongs to a step that is already done.")
              : texts.wrongPage,
        }),
    };
  });
  // Registered once, so the scans keep the order of the page (SIGMA before Goonfleet)
  useEffect(
    () =>
      registerPasteTarget({
        get kind() {
          return pasteTarget.current?.kind ?? "gsf";
        },
        start: () => pasteTarget.current?.start(),
        scan: async (ocr) => pasteTarget.current?.scan(ocr),
        skip: () => pasteTarget.current?.skip(),
        fail: (error, otherPage) => pasteTarget.current?.fail(error, otherPage),
      }),
    [],
  );

  const scanning = state.kind === "scanning";

  return (
    <div className="mt-2" data-testid="screenshot-scan">
      <div className="d-flex flex-wrap align-items-center gap-2">
        <Button size="sm" variant="primary" disabled={scanning} onClick={() => inputRef.current?.click()}>
          {scanning ? <Spinner size="sm" className="me-1" /> : <ScanSearch size={16} className="me-1" />}
          {scanning ? t("Scanning screenshot …") : t("Scan screenshot")}
        </Button>
        <small className="text-body-secondary">{texts.hint}</small>
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          className="d-none"
          aria-label={texts.input}
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            if (file) void scan(file);
          }}
        />
      </div>
      {state.kind === "error" && (
        <Alert variant="danger" className="mt-2 mb-0 py-2" role="alert">
          {state.message}
        </Alert>
      )}
      {state.kind === "done" && (
        <Alert variant={state.found === state.total ? "success" : "warning"} className="mt-2 mb-0 py-2" role="status">
          {kind === "sigma"
            ? t("{{found}} of {{total}} characters found as active.", { found: state.found, total: state.total })
            : t("{{found}} of {{total}} characters found with the status OK.", { found: state.found, total: state.total })}
        </Alert>
      )}
    </div>
  );
};

export default ScreenshotScan;
