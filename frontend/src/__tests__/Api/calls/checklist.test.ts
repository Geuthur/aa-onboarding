// Third Party
import { beforeEach, describe, expect, it, vi } from "vitest";

// AA Onboarding
import { apiClient } from "@/Api/Api";
import {
  checklistQueryKeys,
  confirmStep,
  loadChecklist,
  loadMemberChecklist,
  loadMembers,
  tickStep,
} from "@/Api/calls/checklist";
import { ProjectName } from "@/constants";

const checklist = { user_id: 1, character_name: "Alice", sections: [] };

const ok = (data: unknown) => ({ data, error: undefined, response: new Response() }) as never;
const fail = (error: unknown) => ({ data: undefined, error, response: new Response() }) as never;

describe("Checklist API calls", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("should build the query keys", () => {
    expect(checklistQueryKeys.own).toEqual(["Checklist"]);
    expect(checklistQueryKeys.members(true)).toEqual(["Members", { newbiesOnly: true }]);
    expect(checklistQueryKeys.member(7)).toEqual(["Members", 7, "Checklist"]);
  });

  it("loadChecklist should return the own checklist", async () => {
    vi.spyOn(apiClient, "GET").mockResolvedValueOnce(ok(checklist));

    await expect(loadChecklist()).resolves.toEqual(checklist);
    expect(apiClient.GET).toHaveBeenCalledWith(`/${ProjectName}/api/checklist/`);
  });

  it("loadChecklist should throw the message of the API", async () => {
    vi.spyOn(apiClient, "GET").mockResolvedValueOnce(fail({ error: "Permission Denied" }));

    await expect(loadChecklist()).rejects.toThrow("Permission Denied");
  });

  it("loadChecklist should throw the fixed text without message", async () => {
    vi.spyOn(apiClient, "GET").mockResolvedValueOnce(fail({}));

    await expect(loadChecklist()).rejects.toThrow("Failed to load the checklist");
  });

  it("tickStep should post step, character and state", async () => {
    vi.spyOn(apiClient, "POST").mockResolvedValueOnce(ok(checklist));

    await expect(tickStep("goonfleet", true, 1001)).resolves.toEqual(checklist);
    expect(apiClient.POST).toHaveBeenCalledWith(`/${ProjectName}/api/checklist/tick/`, {
      body: { step: "goonfleet", character_id: 1001, done: true },
    });
  });

  it("tickStep should send null without character", async () => {
    vi.spyOn(apiClient, "POST").mockResolvedValueOnce(ok(checklist));

    await tickStep("sigma_discord", false);

    expect(apiClient.POST).toHaveBeenCalledWith(`/${ProjectName}/api/checklist/tick/`, {
      body: { step: "sigma_discord", character_id: null, done: false },
    });
  });

  it("tickStep should throw the message of the API", async () => {
    vi.spyOn(apiClient, "POST").mockResolvedValueOnce(fail({ error: "Unknown step" }));

    await expect(tickStep("x", true)).rejects.toThrow("Unknown step");
  });

  it("loadMembers should pass the filter", async () => {
    vi.spyOn(apiClient, "GET").mockResolvedValueOnce(ok([]));

    await expect(loadMembers(false)).resolves.toEqual([]);
    expect(apiClient.GET).toHaveBeenCalledWith(`/${ProjectName}/api/members/`, {
      params: { query: { newbies_only: false } },
    });
  });

  it("loadMembers should throw the message of the API", async () => {
    vi.spyOn(apiClient, "GET").mockResolvedValueOnce(fail({ error: "Permission Denied" }));

    await expect(loadMembers(true)).rejects.toThrow("Permission Denied");
  });

  it("loadMemberChecklist should pass the user id", async () => {
    vi.spyOn(apiClient, "GET").mockResolvedValueOnce(ok(checklist));

    await expect(loadMemberChecklist(5)).resolves.toEqual(checklist);
    expect(apiClient.GET).toHaveBeenCalledWith(`/${ProjectName}/api/members/{user_id}/checklist/`, {
      params: { path: { user_id: 5 } },
    });
  });

  it("loadMemberChecklist should throw the fixed text without message", async () => {
    vi.spyOn(apiClient, "GET").mockResolvedValueOnce(fail({}));

    await expect(loadMemberChecklist(5)).rejects.toThrow("Failed to load the checklist of the member");
  });

  it("confirmStep should post the confirmation", async () => {
    vi.spyOn(apiClient, "POST").mockResolvedValueOnce(ok(checklist));

    await expect(confirmStep(5, "goonfleet", true, 1001)).resolves.toEqual(checklist);
    expect(apiClient.POST).toHaveBeenCalledWith(`/${ProjectName}/api/members/{user_id}/confirm/`, {
      params: { path: { user_id: 5 } },
      body: { step: "goonfleet", character_id: 1001, confirmed: true },
    });
  });

  it("confirmStep should throw the message of the API", async () => {
    vi.spyOn(apiClient, "POST").mockResolvedValueOnce(fail({ error: "Permission Denied" }));

    await expect(confirmStep(5, "sigma_discord", true)).rejects.toThrow("Permission Denied");
  });
});
