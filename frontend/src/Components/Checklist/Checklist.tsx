// Third Party
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { formatDate, queryKeys } from "aa-geuthur-react";
import { Alert, Card } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
import { checklistQueryKeys, confirmAll, confirmStep, tickStep } from "@/Api/calls/checklist";
import type { ChecklistSchema } from "@/Api/schema";
import { ChecklistItem, type ChecklistMode } from "@/Components/Checklist/ChecklistItem";

export interface ChecklistProps {
  checklist: ChecklistSchema;
  /** `own`: the member ticks the steps, `mentor`: a mentor confirms them. */
  mode: ChecklistMode;
}

interface Change {
  step: string;
  value: boolean;
  characterId?: number;
  /** Mentor: confirm every character of the step. */
  all?: boolean;
}

/** The checklist of one member: header, one card per section and the buttons of the mode. */
export const Checklist = ({ checklist, mode }: ChecklistProps) => {
  const { t } = useTranslation();
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: ({ step, value, characterId, all }: Change) => {
      if (mode === "own") return tickStep(step, value, characterId);
      if (all) return confirmAll(checklist.user_id, step);
      return confirmStep(checklist.user_id, step, value, characterId);
    },
    onSuccess: (data) => {
      queryClient.setQueryData(
        mode === "own" ? checklistQueryKeys.own : checklistQueryKeys.member(checklist.user_id),
        data,
      );
      // The badge of the menu shows the open steps, the member list their counts.
      void queryClient.invalidateQueries({ queryKey: queryKeys.Menu });
      if (mode === "mentor") {
        void queryClient.invalidateQueries({ queryKey: checklistQueryKeys.allMembers, exact: false });
      }
    },
  });

  return (
    <div>
      <Card className="bg-dark border-secondary mb-3">
        <Card.Body className="d-flex flex-wrap align-items-center gap-3">
          {checklist.portrait_url && (
            <img src={checklist.portrait_url} alt="" className="rounded" width={64} height={64} />
          )}
          <div className="flex-grow-1">
            <h2 className="h4 mb-1 d-flex align-items-center gap-2">
              {checklist.character_name}
              {checklist.is_newbie && <span className="badge bg-info">{t("New member")}</span>}
            </h2>
            {checklist.joined_corporation_at && (
              <small className="text-body-secondary">
                {t("Joined the corporation on {{date}}", { date: formatDate(checklist.joined_corporation_at) })}
              </small>
            )}
          </div>
          <div className="d-flex gap-2">
            <span className={`badge ${checklist.open_count > 0 ? "bg-danger" : "bg-success"}`}>
              {t("{{count}} open", { count: checklist.open_count })}
            </span>
            <span className={`badge ${checklist.unconfirmed_count > 0 ? "bg-warning text-dark" : "bg-secondary"}`}>
              {t("{{count}} unconfirmed", { count: checklist.unconfirmed_count })}
            </span>
          </div>
        </Card.Body>
      </Card>

      {mutation.isError && (
        <Alert variant="danger" role="alert" dismissible onClose={() => mutation.reset()}>
          {mutation.error.message}
        </Alert>
      )}

      {checklist.sections.map((section) => (
        <Card key={section.key} className="bg-dark border-secondary mb-3" data-testid={`section-${section.key}`}>
          <Card.Header className="fw-semibold">{section.title}</Card.Header>
          <ul className="list-group list-group-flush">
            {section.items.map((item) => (
              <ChecklistItem
                key={item.step}
                item={item}
                mode={mode}
                disabled={mutation.isPending}
                onTick={(step, done, characterId) => mutation.mutate({ step, value: done, characterId })}
                onConfirm={(step, confirmed, characterId) => mutation.mutate({ step, value: confirmed, characterId })}
                onConfirmAll={(step) => mutation.mutate({ step, value: true, all: true })}
              />
            ))}
          </ul>
        </Card>
      ))}
    </div>
  );
};

export default Checklist;
