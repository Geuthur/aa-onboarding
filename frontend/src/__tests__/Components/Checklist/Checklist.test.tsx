// Third Party
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { queryKeys } from "aa-geuthur-react";
import { beforeEach, describe, expect, it, vi } from "vitest";

// AA Onboarding
import * as api from "@/Api/calls/checklist";
import type { ChecklistSchema } from "@/Api/schema";
import { Checklist } from "@/Components/Checklist/Checklist";

vi.mock("@/Api/calls/checklist", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/Api/calls/checklist")>();
  return { ...actual, tickStep: vi.fn(), confirmStep: vi.fn(), confirmAll: vi.fn() };
});

const portrait = "https://images.evetech.net/characters/1/portrait?size=64";

const checklist: ChecklistSchema = {
  user_id: 7,
  character_id: 1001,
  character_name: "Alice",
  portrait_url: portrait,
  is_newbie: true,
  joined_corporation_at: "2026-12-01T10:00:00Z",
  open_count: 3,
  unconfirmed_count: 1,
  sections: [
    {
      key: "auth",
      title: "Auth",
      items: [
        {
          step: "characters_registered",
          label: "Register all characters",
          automatic: true,
          mentor_only: false,
          done: false,
          confirmed: false,
          link: "/charlink/",
          characters: [
            {
              character_id: 1001,
              character_name: "Alice",
              portrait_url: portrait,
              done: false,
              confirmed: false,
              missing: ["Wallet", "Assets"],
            },
          ],
        },
        {
          step: "discord",
          label: "Link Discord",
          automatic: true,
          mentor_only: false,
          done: false,
          confirmed: false,
          detail: "No Discord account linked",
          video_url: "/static/videos/discord.mp4",
          link: "/services/",
        },
      ],
    },
    {
      key: "sigma",
      title: "Sigma",
      items: [
        {
          step: "sigma_charlink",
          label: "Sigma CharLink",
          automatic: false,
          mentor_only: false,
          done: false,
          confirmed: false,
          characters: [
            { character_id: 1001, character_name: "Alice", portrait_url: portrait, done: false, confirmed: false, missing: [] },
          ],
        },
        {
          step: "sigma_discord",
          label: "Sigma Discord",
          automatic: false,
          mentor_only: true,
          done: true,
          confirmed: true,
          confirmed_by: "Mentor Bob",
          confirmed_at: "2026-12-02T10:00:00Z",
        },
        {
          step: "sigma_mumble",
          label: "Sigma Mumble",
          automatic: false,
          mentor_only: true,
          done: false,
          confirmed: false,
          video_url: "/static/videos/mumble.mp4",
        },
      ],
    },
    {
      key: "goonfleet",
      title: "Goonfleet",
      items: [
        {
          step: "goonfleet",
          link: "https://gice.goonfleet.com/Manage/Characters",
          label: "Register at Goonfleet",
          automatic: false,
          mentor_only: false,
          done: false,
          confirmed: false,
          characters: [
            { character_id: 1001, character_name: "Alice", portrait_url: portrait, done: false, confirmed: false, missing: [] },
            { character_id: 1002, character_name: "Alice Alt", portrait_url: portrait, done: true, confirmed: false, missing: [] },
          ],
        },
      ],
    },
  ],
};

const setup = (mode: "own" | "mentor", data: ChecklistSchema = checklist) => {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  const invalidate = vi.spyOn(queryClient, "invalidateQueries");
  render(
    <QueryClientProvider client={queryClient}>
      <Checklist checklist={data} mode={mode} />
    </QueryClientProvider>,
  );
  return { queryClient, invalidate };
};

describe("Checklist", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("should render the header and the sections", () => {
    setup("own");

    expect(screen.getByRole("heading", { name: /Alice/ })).toBeInTheDocument();
    expect(screen.getByText("New member")).toBeInTheDocument();
    expect(screen.getByText("3 open")).toBeInTheDocument();
    expect(screen.getByText("1 unconfirmed")).toBeInTheDocument();
    expect(screen.getByText("Auth")).toBeInTheDocument();
    expect(screen.getByText("Sigma")).toBeInTheDocument();
    expect(screen.getByText("Goonfleet")).toBeInTheDocument();
  });

  it("should show detail, open link, missing apps and status of the steps", () => {
    setup("own");

    expect(screen.getByText("No Discord account linked")).toBeInTheDocument();
    const links = screen.getAllByRole("link", { name: "Open" });
    expect(links.map((a) => a.getAttribute("href"))).toEqual([
      "/charlink/",
      "/services/",
      "https://gice.goonfleet.com/Manage/Characters",
    ]);
    expect(links.map((a) => a.getAttribute("target"))).toEqual([null, null, "_blank"]);
    expect(screen.getByText("Missing: Wallet, Assets")).toBeInTheDocument();
    expect(within(screen.getByTestId("item-sigma_charlink")).getByTestId("screenshot-scan")).toBeInTheDocument();
    expect(within(screen.getByTestId("item-goonfleet")).getByTestId("screenshot-scan")).toBeInTheDocument();
    expect(screen.getByText(/Confirmed by Mentor Bob/)).toBeInTheDocument();
    expect(within(screen.getByTestId("character-goonfleet-1001")).getByText("Not registered")).toHaveClass("text-danger");
  });

  it("should not offer buttons for automatic steps", () => {
    setup("own");

    const item = screen.getByTestId("item-discord");
    expect(within(item).queryAllByRole("button").map((button) => button.textContent)).toEqual(["Show example"]);
  });

  it("own mode: no buttons for mentor steps, scan and Undo for character steps", async () => {
    vi.mocked(api.tickStep).mockResolvedValue(checklist);
    const user = userEvent.setup();
    const { invalidate } = setup("own");

    expect(
      within(screen.getByTestId("item-sigma_charlink")).queryAllByRole("button").map((button) => button.textContent),
    ).toEqual(["Show example", "Scan screenshot"]);
    expect(within(screen.getByTestId("item-sigma_discord")).queryByRole("button")).toBeNull();
    expect(within(screen.getByTestId("character-goonfleet-1001")).queryByRole("button")).toBeNull();

    await user.click(within(screen.getByTestId("character-goonfleet-1002")).getByRole("button", { name: /Undo/ }));
    expect(api.tickStep).toHaveBeenCalledWith("goonfleet", false, 1002);
    expect(api.confirmStep).not.toHaveBeenCalled();
    await waitFor(() => expect(invalidate).toHaveBeenCalledWith({ queryKey: queryKeys.Menu }));
  });

  it("should not show the links of the member to a mentor", () => {
    setup("mentor");

    expect(screen.queryByRole("link", { name: "Open" })).not.toBeInTheDocument();
  });

  it("should toggle the example next to the name of a step", async () => {
    const user = userEvent.setup();
    setup("own");

    const sigma = screen.getByTestId("item-sigma_charlink");
    expect(within(sigma).queryByAltText("Example screenshot of the Character Audit of the SIGMA Auth")).not.toBeInTheDocument();
    await user.click(within(sigma).getByRole("button", { name: "Show example" }));
    expect(within(sigma).getByAltText("Example screenshot of the Character Audit of the SIGMA Auth")).toBeInTheDocument();
    expect(within(sigma).getByAltText("Example of the character selection of the EVE login")).toBeInTheDocument();
    expect(within(sigma).getByText(/open "Character\/Corp Audits" > "Character Audit", press "Add Character"/)).toBeInTheDocument();
    expect(within(sigma).queryByAltText(/CharLink/)).not.toBeInTheDocument();
    await user.click(within(sigma).getByRole("button", { name: "Hide example" }));
    expect(within(sigma).queryByAltText("Example screenshot of the Character Audit of the SIGMA Auth")).not.toBeInTheDocument();

    const auth = screen.getByTestId("item-characters_registered");
    await user.click(within(auth).getByRole("button", { name: "Show example" }));
    expect(within(auth).getByAltText("Example of the CharLink page")).toBeInTheDocument();

    const goonfleet = screen.getByTestId("item-goonfleet");
    await user.click(within(goonfleet).getByRole("button", { name: "Show example" }));
    expect(
      within(goonfleet).getByAltText("Example screenshot of the characters page of the GSF Auth"),
    ).toBeInTheDocument();
    expect(within(goonfleet).getByText(/must show "GSF Auth" at the top/)).toBeInTheDocument();
    const discordButtons = within(screen.getByTestId("item-discord")).queryAllByRole("button");
    expect(discordButtons.map((button) => button.textContent)).toEqual(["Show example"]);
  });

  it("should show open characters first and fold many finished ones", async () => {
    const user = userEvent.setup();
    const characters = Array.from({ length: 12 }, (_, index) => ({
      character_id: 2000 + index,
      character_name: `Pilot ${index}`,
      portrait_url: portrait,
      // Pilot 5 is open, pilot 3 waits for a mentor
      done: index !== 5,
      confirmed: index !== 5 && index !== 3,
      missing: [],
    }));
    setup("own", {
      ...checklist,
      sections: checklist.sections.map((section) => ({
        ...section,
        items: section.items.map((item) => (item.step === "goonfleet" ? { ...item, characters } : item)),
      })),
    });

    const goonfleet = screen.getByTestId("item-goonfleet");
    const ids = () => within(goonfleet).getAllByTestId(/^character-/).map((row) => row.dataset.testid);
    expect(ids()).toEqual(["character-goonfleet-2005", "character-goonfleet-2003"]);
    expect(within(goonfleet).getByText("10 of 12 characters done")).toBeInTheDocument();

    await user.click(within(goonfleet).getByRole("button", { name: "Show finished characters" }));
    expect(ids()).toHaveLength(12);
    expect(ids().slice(0, 3)).toEqual(["character-goonfleet-2005", "character-goonfleet-2003", "character-goonfleet-2000"]);
    await user.click(within(goonfleet).getByRole("button", { name: "Hide finished characters" }));
    expect(ids()).toHaveLength(2);

    // Few characters: nothing is folded
    const sigma = screen.getByTestId("item-sigma_charlink");
    expect(within(sigma).queryByRole("button", { name: /finished characters/ })).not.toBeInTheDocument();
  });

  it("should show the video of a step only when one is set", async () => {
    const user = userEvent.setup();
    const videoUrl = "/static/videos/goonfleet.mp4";
    setup("own", {
      ...checklist,
      sections: checklist.sections.map((section) => ({
        ...section,
        items: section.items.map((item) => (item.step === "goonfleet" ? { ...item, video_url: videoUrl } : item)),
      })),
    });

    const goonfleet = screen.getByTestId("item-goonfleet");
    expect(within(goonfleet).queryByLabelText("Video of the step")).not.toBeInTheDocument();
    await user.click(within(goonfleet).getByRole("button", { name: "Show example" }));
    expect(within(goonfleet).getByLabelText("Video of the step")).toHaveAttribute("src", videoUrl);
    // The video comes first, the explanation stays
    expect(within(goonfleet).queryByAltText("Example screenshot of the characters page of the GSF Auth")).not.toBeInTheDocument();
    expect(within(goonfleet).getByText(/must show "GSF Auth" at the top/)).toBeInTheDocument();

    await user.click(within(goonfleet).getByRole("button", { name: "Pictures" }));
    expect(within(goonfleet).getByAltText("Example screenshot of the characters page of the GSF Auth")).toBeInTheDocument();
    expect(within(goonfleet).queryByLabelText("Video of the step")).not.toBeInTheDocument();
    await user.click(within(goonfleet).getByRole("button", { name: "Video" }));
    expect(within(goonfleet).getByLabelText("Video of the step")).toBeInTheDocument();

    const auth = screen.getByTestId("item-characters_registered");
    await user.click(within(auth).getByRole("button", { name: "Show example" }));
    expect(within(auth).queryByLabelText("Video of the step")).not.toBeInTheDocument();
    expect(within(auth).getByAltText("Example of the CharLink page")).toBeInTheDocument();
    expect(within(auth).queryByRole("button", { name: "Pictures" })).not.toBeInTheDocument();
  });

  it("should explain SIGMA Mumble with a video and without pictures, a mentor ticks it", async () => {
    const user = userEvent.setup();
    setup("own");

    const mumble = screen.getByTestId("item-sigma_mumble");
    expect(within(mumble).getByText("A mentor ticks this step with you.")).toBeInTheDocument();
    expect(within(mumble).queryAllByRole("button").map((button) => button.textContent)).toEqual(["Show example"]);
    await user.click(within(mumble).getByRole("button", { name: "Show example" }));
    expect(within(mumble).getByLabelText("Video of the step")).toHaveAttribute("src", "/static/videos/mumble.mp4");
    expect(within(mumble).queryByRole("img", { name: /Example/ })).not.toBeInTheDocument();
    expect(within(mumble).queryByRole("button", { name: "Pictures" })).not.toBeInTheDocument();
    expect(within(mumble).getByText(/^Install Mumble\. On the SIGMA Auth open "Services"/)).toBeInTheDocument();
    expect(within(mumble).queryByText(/^Check it yourself/)).not.toBeInTheDocument();
  });

  it("should show the video and the explanation of Discord", async () => {
    const user = userEvent.setup();
    setup("own");

    const discord = screen.getByTestId("item-discord");
    await user.click(within(discord).getByRole("button", { name: "Show example" }));
    expect(within(discord).getByLabelText("Video of the step")).toHaveAttribute("src", "/static/videos/discord.mp4");
    expect(within(discord).getByText(/press "Authorize"/)).toBeInTheDocument();
    // The video shows another auth, the SIGMA step has no example
    expect(within(screen.getByTestId("item-sigma_discord")).queryByRole("button", { name: "Show example" })).toBeNull();
  });

  it("should explain the screenshot check only where the member can scan", async () => {
    const user = userEvent.setup();
    setup("own");

    const goonfleet = screen.getByTestId("item-goonfleet");
    await user.click(within(goonfleet).getByRole("button", { name: "Show example" }));
    expect(within(goonfleet).getByText(/^Check it yourself/)).toBeInTheDocument();
    // Alliance Auth checks its characters itself
    const auth = screen.getByTestId("item-characters_registered");
    await user.click(within(auth).getByRole("button", { name: "Show example" }));
    expect(within(auth).queryByText(/^Check it yourself/)).not.toBeInTheDocument();
  });

  it("mentor mode: no explanation of the screenshot check", async () => {
    const user = userEvent.setup();
    setup("mentor");

    const goonfleet = screen.getByTestId("item-goonfleet");
    await user.click(within(goonfleet).getByRole("button", { name: "Show example" }));
    expect(within(goonfleet).getByText(/must show "GSF Auth" at the top/)).toBeInTheDocument();
    expect(within(goonfleet).queryByText(/^Check it yourself/)).not.toBeInTheDocument();
  });

  it("mentor mode: Remove confirmation for SIGMA Discord, Confirm for characters call confirmStep", async () => {
    vi.mocked(api.confirmStep).mockResolvedValue(checklist);
    const user = userEvent.setup();
    setup("mentor");

    await user.click(within(screen.getByTestId("character-sigma_charlink-1001")).getByRole("button", { name: /Confirm/ }));
    expect(api.confirmStep).toHaveBeenCalledWith(7, "sigma_charlink", true, 1001);

    await user.click(within(screen.getByTestId("item-sigma_discord")).getByRole("button", { name: "Remove confirmation" }));
    expect(api.confirmStep).toHaveBeenCalledWith(7, "sigma_discord", false, undefined);

    await user.click(within(screen.getByTestId("character-goonfleet-1002")).getByRole("button", { name: /Confirm/ }));
    expect(api.confirmStep).toHaveBeenCalledWith(7, "goonfleet", true, 1002);
    expect(api.tickStep).not.toHaveBeenCalled();
  });

  it("mentor mode: Reset only for scanned characters without confirmation", async () => {
    vi.mocked(api.confirmStep).mockResolvedValue(checklist);
    const user = userEvent.setup();
    setup("mentor");

    expect(within(screen.getByTestId("character-goonfleet-1001")).queryByRole("button", { name: /Reset/ })).toBeNull();
    await user.click(within(screen.getByTestId("character-goonfleet-1002")).getByRole("button", { name: /Reset/ }));
    expect(api.confirmStep).toHaveBeenCalledWith(7, "goonfleet", false, 1002);
  });

  it("mentor mode: Confirm all per step with characters", async () => {
    vi.mocked(api.confirmAll).mockResolvedValue(checklist);
    const user = userEvent.setup();
    setup("mentor");

    expect(within(screen.getByTestId("item-sigma_discord")).queryByRole("button", { name: "Confirm all" })).toBeNull();
    await user.click(within(screen.getByTestId("item-goonfleet")).getByRole("button", { name: "Confirm all" }));
    expect(api.confirmAll).toHaveBeenCalledWith(7, "goonfleet");
    expect(api.confirmStep).not.toHaveBeenCalled();
  });

  it("own mode: no Confirm all", () => {
    setup("own");

    expect(screen.queryByRole("button", { name: "Confirm all" })).toBeNull();
  });

  it("mentor mode: a step the member has not ticked can be confirmed", async () => {
    vi.mocked(api.confirmStep).mockResolvedValue(checklist);
    const user = userEvent.setup();
    setup("mentor");

    await user.click(within(screen.getByTestId("character-goonfleet-1001")).getByRole("button", { name: /Confirm/ }));
    expect(api.confirmStep).toHaveBeenCalledWith(7, "goonfleet", true, 1001);
  });

  it("should store the answer as new query data", async () => {
    const updated = { ...checklist, open_count: 2 };
    vi.mocked(api.tickStep).mockResolvedValue(updated);
    const user = userEvent.setup();
    const { queryClient } = setup("own");

    await user.click(within(screen.getByTestId("character-goonfleet-1002")).getByRole("button", { name: /Undo/ }));

    await waitFor(() => expect(queryClient.getQueryData(api.checklistQueryKeys.own)).toEqual(updated));
  });

  it("should show the error of a failed mutation", async () => {
    vi.mocked(api.tickStep).mockRejectedValue(new Error("Unknown step"));
    const user = userEvent.setup();
    setup("own");

    await user.click(within(screen.getByTestId("character-goonfleet-1002")).getByRole("button", { name: /Undo/ }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Unknown step");
  });
});
