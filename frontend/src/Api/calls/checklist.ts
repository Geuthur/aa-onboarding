// Third Party
import { apiErrorMessage } from "aa-geuthur-react";

// AA Onboarding
import { apiClient } from "@/Api/Api";
import type { ChecklistSchema, MemberSchema } from "@/Api/schema";
import { ProjectName } from "@/constants";

/*
 * A failed request throws the message of the API (`{"error": …}`) so the user reads the reason,
 * and the fixed text only when the API sent none.
 */

/** Query keys of the checklist. */
export const checklistQueryKeys = {
  own: ["Checklist"] as const,
  members: (newbiesOnly: boolean) => ["Members", { newbiesOnly }] as const,
  allMembers: ["Members"] as const,
  member: (userId: number) => ["Members", userId, "Checklist"] as const,
};

export async function loadChecklist(): Promise<ChecklistSchema> {
  const { data, error } = await apiClient.GET(`/${ProjectName}/api/checklist/`);
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to load the checklist"));
  }
  return data;
}

export async function tickStep(step: string, done: boolean, characterId?: number | null): Promise<ChecklistSchema> {
  const { data, error } = await apiClient.POST(`/${ProjectName}/api/checklist/tick/`, {
    body: { step, character_id: characterId ?? null, done },
  });
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to save the step"));
  }
  return data;
}

/** Tick a character step (e.g. Goonfleet) for several own characters at once. */
export async function tickCharacters(step: string, characterIds: number[]): Promise<ChecklistSchema> {
  const { data, error } = await apiClient.POST(`/${ProjectName}/api/checklist/tick-characters/`, {
    body: { step, character_ids: characterIds },
  });
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to save the step"));
  }
  return data;
}

export async function loadMembers(newbiesOnly: boolean): Promise<MemberSchema[]> {
  const { data, error } = await apiClient.GET(`/${ProjectName}/api/members/`, {
    params: { query: { newbies_only: newbiesOnly } },
  });
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to load the members"));
  }
  return data;
}

export async function loadMemberChecklist(userId: number): Promise<ChecklistSchema> {
  const { data, error } = await apiClient.GET(`/${ProjectName}/api/members/{user_id}/checklist/`, {
    params: { path: { user_id: userId } },
  });
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to load the checklist of the member"));
  }
  return data;
}

export async function confirmStep(
  userId: number,
  step: string,
  confirmed: boolean,
  characterId?: number | null,
): Promise<ChecklistSchema> {
  const { data, error } = await apiClient.POST(`/${ProjectName}/api/members/{user_id}/confirm/`, {
    params: { path: { user_id: userId } },
    body: { step, character_id: characterId ?? null, confirmed },
  });
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to confirm the step"));
  }
  return data;
}

export async function confirmAll(userId: number, step: string): Promise<ChecklistSchema> {
  const { data, error } = await apiClient.POST(`/${ProjectName}/api/members/{user_id}/confirm-all/`, {
    params: { path: { user_id: userId } },
    body: { step },
  });
  if (error || !data) {
    throw new Error(apiErrorMessage(error, "Failed to confirm the step"));
  }
  return data;
}
