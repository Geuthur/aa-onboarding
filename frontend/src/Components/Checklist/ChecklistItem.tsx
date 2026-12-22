// React
import { useState } from "react";

// Third Party
import { formatDate } from "aa-geuthur-react";
import { CircleCheck, CircleX, Clock } from "lucide-react";
import { Button } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import type { ChecklistCharacterSchema, ChecklistItemSchema } from "@/Api/schema";
import { SCAN_KINDS } from "@/Components/Checklist/screenshotScan";
import { ScreenshotScan } from "@/Components/Checklist/ScreenshotScan";
import { StepExample, StepExampleButton } from "@/Components/Checklist/StepExample";
import { hasStepExample } from "@/Components/Checklist/stepExamples";

export type ChecklistMode = "own" | "mentor";

export interface ChecklistItemProps {
  item: ChecklistItemSchema;
  mode: ChecklistMode;
  /** A mutation is running, the buttons are disabled. */
  disabled?: boolean;
  /** Own mode: untick a character the screenshot scan ticked (`done` false). */
  onTick: (step: string, done: boolean, characterId?: number) => void;
  /**
   * Mentor mode: tick a mentor step or confirm a character, and undo it; `false` on a
   * scanned character without confirmation resets it to open.
   */
  onConfirm: (step: string, confirmed: boolean, characterId?: number) => void;
  /** Mentor mode: confirm every character of a step. */
  onConfirmAll?: (step: string) => void;
}

type Status = "confirmed" | "unconfirmed" | "done" | "open";

const STATUS_CLASS: Record<Status, string> = {
  confirmed: "text-success",
  done: "text-success",
  unconfirmed: "text-warning",
  open: "text-danger",
};

const StatusIcon = ({ status }: { status: Status }) => {
  const { t } = useTranslation();
  const props = { size: 20, className: `flex-shrink-0 ${STATUS_CLASS[status]}` };
  if (status === "unconfirmed") {
    return <Clock {...props} role="img" aria-label={t("Not confirmed")} />;
  }
  if (status === "open") {
    return <CircleX {...props} role="img" aria-label={t("Open")} />;
  }
  return <CircleCheck {...props} role="img" aria-label={t("Done")} />;
};

/** Status of a manual step or character: confirmed, ticked but not confirmed, or open. */
const manualStatus = (done: boolean, confirmed: boolean): Status => {
  if (confirmed) return "confirmed";
  return done ? "unconfirmed" : "open";
};

interface ActionButtonProps {
  mode: ChecklistMode;
  /** Only a mentor ticks the step, the tick is the confirmation. */
  mentorOnly: boolean;
  done: boolean;
  confirmed: boolean;
  disabled: boolean;
  label?: string;
  onTick: (done: boolean) => void;
  onConfirm: (confirmed: boolean) => void;
}

/**
 * Buttons of a manual step:
 * - member: Undo for a character the screenshot scan ticked and no mentor confirmed yet
 * - mentor: Confirm/Remove confirmation, and Reset for a scanned character without confirmation
 */
const ActionButton = ({ mode, mentorOnly, done, confirmed, disabled, label, onTick, onConfirm }: ActionButtonProps) => {
  const { t } = useTranslation();
  const suffix = label ? ` ${label}` : "";
  if (mode === "own") {
    // A confirmed character stays, only the mentor removes the confirmation
    if (mentorOnly || !done || confirmed) return null;
    return (
      <Button
        size="sm"
        variant="secondary"
        disabled={disabled}
        aria-label={`${t("Undo")}${suffix}`}
        onClick={() => onTick(false)}
      >
        {t("Undo")}
      </Button>
    );
  }
  // The tick of a mentor step is its confirmation
  const isConfirmed = mentorOnly ? done : confirmed;
  if (isConfirmed) {
    return (
      <Button
        size="sm"
        variant="secondary"
        disabled={disabled}
        aria-label={`${t("Remove confirmation")}${suffix}`}
        onClick={() => onConfirm(false)}
      >
        {t("Remove confirmation")}
      </Button>
    );
  }
  return (
    <div className="d-flex gap-2">
      <Button
        size="sm"
        variant="success"
        disabled={disabled}
        aria-label={`${t("Confirm")}${suffix}`}
        onClick={() => onConfirm(true)}
      >
        {t("Confirm")}
      </Button>
      {!mentorOnly && done && (
        <Button
          size="sm"
          variant="secondary"
          disabled={disabled}
          aria-label={`${t("Reset")}${suffix}`}
          onClick={() => onConfirm(false)}
        >
          {t("Reset")}
        </Button>
      )}
    </div>
  );
};

const ConfirmedText = ({ by, at }: { by?: string | null; at?: string | null }) => {
  const { t } = useTranslation();
  return (
    <small className="text-success d-block">
      {t("Confirmed by {{name}}", { name: by ?? "-" })}
      {at ? ` · ${formatDate(at)}` : ""}
    </small>
  );
};

/** Status of a character: automatic steps know only done and open. */
const characterStatus = (item: ChecklistItemSchema, character: ChecklistCharacterSchema): Status => {
  if (!item.automatic) return manualStatus(character.done, character.confirmed);
  return character.done ? "done" : "open";
};

const CharacterRow = ({
  item,
  character,
  mode,
  disabled,
  onTick,
  onConfirm,
}: {
  item: ChecklistItemSchema;
  character: ChecklistCharacterSchema;
} & Omit<ChecklistItemProps, "item">) => {
  const { t } = useTranslation();
  const manual = !item.automatic;
  const status = characterStatus(item, character);

  return (
    <li className="d-flex align-items-center gap-2 py-1" data-testid={`character-${item.step}-${character.character_id}`}>
      <StatusIcon status={status} />
      <img src={character.portrait_url} alt="" className="rounded" width={24} height={24} />
      <div className="flex-grow-1" style={{ minWidth: 0 }}>
        <span className={status === "open" ? "text-danger fw-semibold" : ""}>{character.character_name}</span>
        {status === "open" && manual && <small className="text-danger ms-2">{t("Not registered")}</small>}
        {status === "unconfirmed" && <small className="text-warning ms-2">{t("Not confirmed")}</small>}
        {status === "confirmed" && <small className="text-success ms-2">{t("Confirmed")}</small>}
        {character.missing.length > 0 && (
          <small className="text-danger d-block">{t("Missing: {{apps}}", { apps: character.missing.join(", ") })}</small>
        )}
      </div>
      {manual && (
        <ActionButton
          mode={mode}
          mentorOnly={item.mentor_only}
          done={character.done}
          confirmed={character.confirmed}
          disabled={disabled ?? false}
          label={character.character_name}
          onTick={(done) => onTick(item.step, done, character.character_id)}
          onConfirm={(confirmed) => onConfirm(item.step, confirmed, character.character_id)}
        />
      )}
    </li>
  );
};

/** More finished characters than this are folded away, so the open ones stay in view. */
const MAX_FINISHED_SHOWN = 8;

/**
 * The characters of a step, side by side where the page is wide enough: first the ones
 * that need something (open, then not confirmed), then the finished ones.
 */
const CharacterList = ({ item, ...rowProps }: ChecklistItemProps) => {
  const { t } = useTranslation();
  const [showFinished, setShowFinished] = useState(false);
  const characters = item.characters ?? [];
  const withStatus = (...statuses: Status[]) =>
    characters.filter((character) => statuses.includes(characterStatus(item, character)));
  const pending = [...withStatus("open"), ...withStatus("unconfirmed")];
  const finished = withStatus("done", "confirmed");
  const canFold = finished.length > MAX_FINISHED_SHOWN;
  // Room for the name, for the status and Undo, or for the buttons of a mentor
  const columnWidth = item.automatic ? 240 : rowProps.mode === "own" ? 320 : 420;
  const shown = canFold && !showFinished ? pending : [...pending, ...finished];

  return (
    <div className="ms-4 mt-2">
      {canFold && (
        <div className="d-flex flex-wrap align-items-center gap-2 mb-1">
          <small className="text-body-secondary">
            {t("{{done}} of {{total}} characters done", { done: finished.length, total: characters.length })}
          </small>
          <Button
            size="sm"
            variant="secondary"
            aria-expanded={showFinished}
            onClick={() => setShowFinished((value) => !value)}
          >
            {showFinished ? t("Hide finished characters") : t("Show finished characters")}
          </Button>
        </div>
      )}
      {shown.length > 0 && (
        <ul
          className="list-unstyled mb-0 d-grid column-gap-4"
          style={{ gridTemplateColumns: `repeat(auto-fill, minmax(min(100%, ${columnWidth}px), 1fr))` }}
        >
          {shown.map((character) => (
            <CharacterRow key={character.character_id} item={item} character={character} {...rowProps} />
          ))}
        </ul>
      )}
    </div>
  );
};

/** One step of the checklist with status, detail, link and the buttons of the mode. */
export const ChecklistItem = ({ item, mode, disabled = false, onTick, onConfirm, onConfirmAll }: ChecklistItemProps) => {
  const { t } = useTranslation();
  const manual = !item.automatic;
  const hasCharacters = (item.characters?.length ?? 0) > 0;
  const status: Status = manual ? manualStatus(item.done, item.confirmed) : item.done ? "done" : "open";
  const [showExample, setShowExample] = useState(false);
  const canScan = mode === "own" && item.step in SCAN_KINDS && hasCharacters && !item.done;

  return (
    <li className="list-group-item bg-transparent" data-testid={`item-${item.step}`}>
      <div className="d-flex align-items-start gap-2">
        <StatusIcon status={status} />
        {/* minWidth 0: the video and the images of the example shrink on a phone */}
        <div className="flex-grow-1" style={{ minWidth: 0 }}>
          <div className="d-flex flex-wrap align-items-center gap-2">
            <span className="fw-semibold">{item.label}</span>
            {hasStepExample(item.step) && (
              <StepExampleButton
                step={item.step}
                shown={showExample}
                onToggle={() => setShowExample((value) => !value)}
              />
            )}
          </div>
          {showExample && <StepExample step={item.step} videoUrl={item.video_url} scan={canScan} />}
          {item.detail && <small className="text-body-secondary d-block">{item.detail}</small>}
          {manual && status === "unconfirmed" && !hasCharacters && (
            <small className="text-warning d-block">{t("Not confirmed")}</small>
          )}
          {manual && item.confirmed && !hasCharacters && <ConfirmedText by={item.confirmed_by} at={item.confirmed_at} />}
          {mode === "own" && item.mentor_only && !item.done && (
            <small className="text-body-secondary d-block">{t("A mentor ticks this step with you.")}</small>
          )}
          {canScan && <ScreenshotScan item={item} />}
        </div>
        <div className="d-flex gap-2 flex-shrink-0">
          {mode === "own" && item.link && !item.done && (
            <a
              className="btn btn-sm btn-primary"
              href={item.link}
              // Links to another auth open in a new tab, the checklist stays open
              {...(item.link.startsWith("http") ? { target: "_blank", rel: "noopener noreferrer" } : {})}
            >
              {t("Open")}
            </a>
          )}
          {mode === "mentor" && manual && hasCharacters && !item.confirmed && onConfirmAll && (
            <Button size="sm" variant="success" disabled={disabled} onClick={() => onConfirmAll(item.step)}>
              {t("Confirm all")}
            </Button>
          )}
          {manual && !hasCharacters && (
            <ActionButton
              mode={mode}
              mentorOnly={item.mentor_only}
              done={item.done}
              confirmed={item.confirmed}
              disabled={disabled}
              onTick={(done) => onTick(item.step, done)}
              onConfirm={(confirmed) => onConfirm(item.step, confirmed)}
            />
          )}
        </div>
      </div>
      {hasCharacters && (
        <CharacterList item={item} mode={mode} disabled={disabled} onTick={onTick} onConfirm={onConfirm} />
      )}
    </li>
  );
};

export default ChecklistItem;
