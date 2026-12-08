// Third Party
import { render, screen } from "@testing-library/react";
import { createQueryClient } from "aa-geuthur-react";
import { describe, expect, it, vi } from "vitest";

// AA Onboarding
import { ProjectName } from "@/constants";

// The retry rule itself (network errors and 502/503/504 only) is tested in aa-geuthur-react.
vi.mock("aa-geuthur-react", async (importOriginal) => {
  const actual = await importOriginal<typeof import("aa-geuthur-react")>();
  const { Outlet } = await import("react-router-dom");
  return {
    ...actual,
    createQueryClient: vi.fn(actual.createQueryClient),
    AaReactProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
    AuthBase: () => <Outlet />,
  };
});
vi.mock("@/Pages/ChecklistPage", () => ({ default: () => <div>own checklist page</div> }));
vi.mock("@/Pages/MembersPage", () => ({ default: () => <div>members page</div> }));
vi.mock("@/Pages/MemberChecklistPage", () => ({ default: () => <div>member checklist page</div> }));

const renderAt = async (path: string) => {
  window.history.pushState({}, "", path);
  const { default: Routing } = await import("@/Routing");
  render(<Routing />);
};

describe("Routing", () => {
  it("creates the QueryClient with createQueryClient, so 4xx answers are not retried", async () => {
    await import("@/Routing");

    expect(createQueryClient).toHaveBeenCalledOnce();
  });

  it("shows the own checklist on the index route", async () => {
    await renderAt(`/${ProjectName}/`);

    expect(screen.getByText("own checklist page")).toBeInTheDocument();
  });

  it("shows the members on /members/", async () => {
    await renderAt(`/${ProjectName}/members/`);

    expect(screen.getByText("members page")).toBeInTheDocument();
  });

  it("shows the checklist of a member on /members/:userId/", async () => {
    await renderAt(`/${ProjectName}/members/7/`);

    expect(screen.getByText("member checklist page")).toBeInTheDocument();
  });
});
