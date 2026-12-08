// React
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

// Third Party
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "aa-geuthur-react";
import { ImageIcon, ScanSearch } from "lucide-react";
import { Alert, Button, Figure, Spinner } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import { checklistQueryKeys, tickCharacters } from "@/Api/calls/checklist";
import type { ChecklistItemSchema } from "@/Api/schema";
// Inlined as data URL, so it works from the Django static folder without a base path
import exampleImage from "@/assets/gsf-auth-example.png?inline";
import { matchScreenshot, recognizeScreenshot } from "@/Components/Checklist/screenshotScan";

export interface ScreenshotScanProps {
  /** The Goonfleet step with the characters of the member. */
  item: ChecklistItemSchema;
}

type ScanState =
  | { kind: "idle" }
  | { kind: "scanning" }
  | { kind: "error"; message: string }
  | { kind: "done"; found: number; total: number };

/**
 * Scan a screenshot of the characters page of the GSF Auth and tick every character found
 * with the status "OK". The image is only read in the browser; a mentor still confirms.
 */
export const ScreenshotScan = ({ item }: ScreenshotScanProps) => {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<ScanState>({ kind: "idle" });
  const [showExample, setShowExample] = useState(false);
  const characters = useMemo(() => item.characters ?? [], [item.characters]);

  const { mutateAsync } = useMutation({
    mutationFn: (characterIds: number[]) => tickCharacters(item.step, characterIds),
    onSuccess: (data) => {
      queryClient.setQueryData(checklistQueryKeys.own, data);
      void queryClient.invalidateQueries({ queryKey: queryKeys.Menu });
    },
  });

  const scan = useCallback(
    async (image: Blob) => {
      setState({ kind: "scanning" });
      try {
        const result = matchScreenshot(await recognizeScreenshot(image), characters);
        if (!result.isGsfAuth) {
          setState({ kind: "error", message: t("This is not a screenshot of the GSF Auth characters page.") });
          return;
        }
        const open = characters
          .filter((character) => !character.done && result.foundIds.includes(character.character_id))
          .map((character) => character.character_id);
        if (open.length > 0) {
          await mutateAsync(open);
        }
        setState({ kind: "done", found: result.foundIds.length, total: characters.length });
      } catch (error) {
        setState({
          kind: "error",
          message: error instanceof Error ? error.message : t("The screenshot could not be read."),
        });
      }
    },
    [characters, mutateAsync, t],
  );

  // Paste a screenshot anywhere on the page (Ctrl+V)
  useEffect(() => {
    const onPaste = (event: ClipboardEvent) => {
      const file = Array.from(event.clipboardData?.files ?? []).find((f) => f.type.startsWith("image/"));
      if (file) {
        event.preventDefault();
        void scan(file);
      }
    };
    document.addEventListener("paste", onPaste);
    return () => document.removeEventListener("paste", onPaste);
  }, [scan]);

  const scanning = state.kind === "scanning";

  return (
    <div className="mt-2" data-testid="screenshot-scan">
      <div className="d-flex flex-wrap align-items-center gap-2">
        <Button size="sm" variant="primary" disabled={scanning} onClick={() => inputRef.current?.click()}>
          {scanning ? <Spinner size="sm" className="me-1" /> : <ScanSearch size={16} className="me-1" />}
          {scanning ? t("Scanning screenshot …") : t("Scan screenshot")}
        </Button>
        <Button
          size="sm"
          variant="secondary"
          aria-expanded={showExample}
          aria-controls="gsf-auth-example"
          onClick={() => setShowExample((value) => !value)}
        >
          <ImageIcon size={16} className="me-1" />
          {showExample ? t("Hide example") : t("Show example")}
        </Button>
        <small className="text-body-secondary">
          {t("Paste (Ctrl+V) or choose a screenshot of the characters page of the GSF Auth.")}
        </small>
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          className="d-none"
          aria-label={t("Screenshot of the GSF Auth")}
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            if (file) void scan(file);
          }}
        />
      </div>
      {showExample && (
        <Figure id="gsf-auth-example" className="mt-2 mb-0 d-block">
          <Figure.Image
            src={exampleImage}
            alt={t("Example screenshot of the characters page of the GSF Auth")}
            className="border rounded mb-1"
            fluid
            style={{ maxWidth: 600 }}
          />
          <Figure.Caption>
            {t(
              'The screenshot must show "GSF Auth" at the top and every character with the status "OK" below its name.',
            )}
          </Figure.Caption>
        </Figure>
      )}
      {state.kind === "error" && (
        <Alert variant="danger" className="mt-2 mb-0 py-2" role="alert">
          {state.message}
        </Alert>
      )}
      {state.kind === "done" && (
        <Alert variant={state.found === state.total ? "success" : "warning"} className="mt-2 mb-0 py-2" role="status">
          {t("{{found}} of {{total}} characters found with the status OK.", { found: state.found, total: state.total })}
        </Alert>
      )}
    </div>
  );
};

export default ScreenshotScan;
