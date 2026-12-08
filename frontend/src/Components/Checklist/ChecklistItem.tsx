// Third Party
import { formatDate } from "aa-geuthur-react";
import { CircleCheck, CircleX, Clock } from "lucide-react";
import { Button } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import type { ChecklistCharacterSchema, ChecklistItemSchema } from "@/Api/schema";
import { ScreenshotScan } from "@/Components/Checklist/ScreenshotScan";

/** Step whose characters can be ticked from a screenshot of the GSF Auth. */
const SCREENSHOT_STEP = "goonfleet";

export type ChecklistMode = "own" | "mentor";

export interface ChecklistItemProps {
  item: ChecklistItemSchema;
  mode: ChecklistMode;
  /** A mutation is running, the buttons are disabled. */
  disabled?: boolean;
  /** Own mode: tick (`done` true) or untick a manual step, `characterId` for character steps. */
  onTick: (step: string, done: boolean, characterId?: number) => void;
  /** Mentor mode: confirm or remove the confirmation of a manual step. */
  onConfirm: (step: string, confirmed: boolean, characterId?: number) => void;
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
  done: boolean;
  confirmed: boolean;
  disabled: boolean;
  label?: string;
  onTick: (done: boolean) => void;
  onConfirm: (confirmed: boolean) => void;
}

/** Done/Undo for the member, Confirm/Remove confirmation for the mentor. */
const ActionButton = ({ mode, done, confirmed, disabled, label, onTick, onConfirm }: ActionButtonProps) => {
  const { t } = useTranslation();
  const suffix = label ? ` ${label}` : "";
  if (mode === "own") {
    return (
      <Button
        size="sm"
        variant={done ? "outline-secondary" : "success"}
        disabled={disabled}
        aria-label={`${done ? t("Undo") : t("Done")}${suffix}`}
        onClick={() => onTick(!done)}
      >
        {done ? t("Undo") : t("Done")}
      </Button>
    );
  }
  return (
    <Button
      size="sm"
      variant={confirmed ? "outline-secondary" : "success"}
      disabled={disabled}
      aria-label={`${confirmed ? t("Remove confirmation") : t("Confirm")}${suffix}`}
      onClick={() => onConfirm(!confirmed)}
    >
      {confirmed ? t("Remove confirmation") : t("Confirm")}
    </Button>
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
  const status: Status = manual ? manualStatus(character.done, character.confirmed) : character.done ? "done" : "open";

  return (
    <li className="d-flex align-items-center gap-2 py-1" data-testid={`character-${item.step}-${character.character_id}`}>
      <StatusIcon status={status} />
      <img src={character.portrait_url} alt="" className="rounded" width={24} height={24} />
      <div className="flex-grow-1">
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

/** One step of the checklist with status, detail, link and the buttons of the mode. */
export const ChecklistItem = ({ item, mode, disabled = false, onTick, onConfirm }: ChecklistItemProps) => {
  const { t } = useTranslation();
  const manual = !item.automatic;
  const hasCharacters = (item.characters?.length ?? 0) > 0;
  const status: Status = manual ? manualStatus(item.done, item.confirmed) : item.done ? "done" : "open";

  return (
    <li className="list-group-item bg-transparent" data-testid={`item-${item.step}`}>
      <div className="d-flex align-items-start gap-2">
        <StatusIcon status={status} />
        <div className="flex-grow-1">
          <div className="fw-semibold">{item.label}</div>
          {item.detail && <small className="text-body-secondary d-block">{item.detail}</small>}
          {manual && status === "unconfirmed" && !hasCharacters && (
            <small className="text-warning d-block">{t("Not confirmed")}</small>
          )}
          {manual && item.confirmed && !hasCharacters && <ConfirmedText by={item.confirmed_by} at={item.confirmed_at} />}
          {mode === "own" && item.step === SCREENSHOT_STEP && hasCharacters && !item.done && (
            <ScreenshotScan item={item} />
          )}
        </div>
        <div className="d-flex gap-2 flex-shrink-0">
          {item.link && !item.done && (
            <a className="btn btn-sm btn-outline-light" href={item.link}>
              {t("Open")}
            </a>
          )}
          {manual && !hasCharacters && (
            <ActionButton
              mode={mode}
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
        <ul className="list-unstyled ms-4 mt-2 mb-0">
          {item.characters?.map((character) => (
            <CharacterRow
              key={character.character_id}
              item={item}
              character={character}
              mode={mode}
              disabled={disabled}
              onTick={onTick}
              onConfirm={onConfirm}
            />
          ))}
        </ul>
      )}
    </li>
  );
};

export default ChecklistItem;
