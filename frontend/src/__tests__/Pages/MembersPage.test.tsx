// React
import { MemoryRouter, Route, Routes } from "react-router-dom";

// Third Party
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { NuqsTestingAdapter } from "nuqs/adapters/testing";
import { beforeEach, describe, expect, it, vi } from "vitest";

// AA Onboarding
import * as api from "@/Api/calls/checklist";
import type { MemberSchema } from "@/Api/schema";
import { ProjectName } from "@/constants";
import { MembersPage } from "@/Pages/MembersPage";

vi.mock("@/Api/calls/checklist", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/Api/calls/checklist")>();
  return { ...actual, loadMembers: vi.fn() };
});

const member: MemberSchema = {
  user_id: 7,
  character_id: 1001,
  character_name: "Alice",
  portrait_url: "https://images.evetech.net/characters/1001/portrait?size=64",
  corporation_name: "Alpha Corp",
  joined_corporation_at: "2026-12-01T10:00:00Z",
  is_newbie: true,
  open_count: 4,
  unconfirmed_count: 2,
};

const renderPage = () => {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <NuqsTestingAdapter>
        <MemoryRouter initialEntries={[`/${ProjectName}/members/`]}>
          <Routes>
            <Route path={`/${ProjectName}/members/`} element={<MembersPage />} />
            <Route path={`/${ProjectName}/members/:userId/`} element={<div>Member detail</div>} />
          </Routes>
        </MemoryRouter>
      </NuqsTestingAdapter>
    </QueryClientProvider>,
  );
};

describe("MembersPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("should list the members of the new members by default", async () => {
    vi.mocked(api.loadMembers).mockResolvedValue([member]);

    renderPage();

    expect(await screen.findByText("Alice")).toBeInTheDocument();
    expect(screen.getByText("Alpha Corp")).toBeInTheDocument();
    expect(screen.getByText("4")).toHaveClass("bg-danger");
    expect(screen.getByText("2")).toHaveClass("bg-warning");
    expect(api.loadMembers).toHaveBeenCalledWith(true);
    expect(screen.getByLabelText("Only new members")).toBeChecked();
  });

  it("should load all members when the switch is turned off", async () => {
    vi.mocked(api.loadMembers).mockResolvedValue([member]);
    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Alice");

    await user.click(screen.getByLabelText("Only new members"));

    await vi.waitFor(() => expect(api.loadMembers).toHaveBeenCalledWith(false));
  });

  it("should open the checklist of the member with the button", async () => {
    vi.mocked(api.loadMembers).mockResolvedValue([member]);
    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("link", { name: "Open the checklist of Alice" }));

    expect(await screen.findByText("Member detail")).toBeInTheDocument();
  });

  it("should not open the checklist on a click on the row", async () => {
    vi.mocked(api.loadMembers).mockResolvedValue([member]);
    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByText("Alice"));

    expect(screen.queryByText("Member detail")).not.toBeInTheDocument();
  });

  it("should show the empty text without members", async () => {
    vi.mocked(api.loadMembers).mockResolvedValue([]);

    renderPage();

    expect(await screen.findByText("No members found.")).toBeInTheDocument();
  });
});
