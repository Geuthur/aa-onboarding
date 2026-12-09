// Third Party
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

// AA Onboarding
import * as api from "@/Api/calls/checklist";
import type { ChecklistItemSchema, ChecklistSchema } from "@/Api/schema";
import { ScreenshotScan } from "@/Components/Checklist/ScreenshotScan";
import * as scan from "@/Components/Checklist/screenshotScan";

vi.mock("@/Api/calls/checklist", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/Api/calls/checklist")>();
  return { ...actual, tickCharacters: vi.fn() };
});

vi.mock("@/Components/Checklist/screenshotScan", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/Components/Checklist/screenshotScan")>();
  return { ...actual, recognizeScreenshot: vi.fn() };
});

const character = (id: number, name: string, done = false) => ({
  character_id: id,
  character_name: name,
  portrait_url: "",
  done,
  confirmed: false,
  missing: [],
});

const item: ChecklistItemSchema = {
  step: "goonfleet",
  label: "Register the character",
  automatic: false,
  mentor_only: false,
  done: false,
  confirmed: false,
  characters: [character(1, "Alpha Pilot"), character(2, "Bravo Miner", true), character(3, "Delta Hauler")],
};

const word = (text: string, x: number, y: number) => ({ text, bbox: { x0: x, y0: y, x1: x + 50, y1: y + 16 } });
const ocrLine = (words: ReturnType<typeof word>[]) => ({ words, bbox: { ...words[0].bbox } });

const gsfPage = {
  height: 1000,
  lines: [
    ocrLine([word("GSF", 10, 10), word("Auth", 60, 10)]),
    ocrLine([word("Alpha", 90, 300), word("Pilot", 150, 300), word("Bravo", 390, 300), word("Miner", 450, 300)]),
    ocrLine([word("OK", 90, 322), word("OK", 390, 322)]),
  ],
};

const renderScan = (scanItem: ChecklistItemSchema = item) => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <ScreenshotScan item={scanItem} />
    </QueryClientProvider>,
  );
  return client;
};

const renderBoth = () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <ScreenshotScan item={{ ...item, step: "sigma_charlink" }} />
      <ScreenshotScan item={item} />
    </QueryClientProvider>,
  );
};

const image = () => new File(["png"], "gsf.png", { type: "image/png" });

describe("ScreenshotScan", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("should tick the open characters found on the screenshot", async () => {
    vi.mocked(scan.recognizeScreenshot).mockResolvedValueOnce(gsfPage);
    vi.mocked(api.tickCharacters).mockResolvedValueOnce({ user_id: 7 } as ChecklistSchema);
    const client = renderScan();

    await userEvent.upload(screen.getByLabelText("Screenshot of the GSF Auth"), image());

    await waitFor(() => expect(api.tickCharacters).toHaveBeenCalledWith("goonfleet", [1]));
    expect(await screen.findByRole("status")).toHaveTextContent("2 of 3 characters found with the status OK.");
    expect(client.getQueryData(api.checklistQueryKeys.own)).toEqual({ user_id: 7 });
  });

  it("should scan a pasted screenshot", async () => {
    vi.mocked(scan.recognizeScreenshot).mockResolvedValueOnce(gsfPage);
    vi.mocked(api.tickCharacters).mockResolvedValueOnce({ user_id: 7 } as ChecklistSchema);
    renderScan();

    fireEvent.paste(document, { clipboardData: { files: [image()] } });

    await waitFor(() => expect(scan.recognizeScreenshot).toHaveBeenCalledOnce());
    await waitFor(() => expect(api.tickCharacters).toHaveBeenCalledWith("goonfleet", [1]));
  });

  it("should read a pasted screenshot once and only scan with the scan of its page", async () => {
    vi.mocked(scan.recognizeScreenshot).mockResolvedValueOnce(gsfPage);
    vi.mocked(api.tickCharacters).mockResolvedValueOnce({ user_id: 7 } as ChecklistSchema);
    renderBoth();

    fireEvent.paste(document, { clipboardData: { files: [image()] } });

    await waitFor(() => expect(api.tickCharacters).toHaveBeenCalledWith("goonfleet", [1]));
    expect(api.tickCharacters).toHaveBeenCalledOnce();
    expect(scan.recognizeScreenshot).toHaveBeenCalledOnce();
    expect(await screen.findByRole("status")).toHaveTextContent("2 of 3 characters found with the status OK.");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("should show one error when a pasted screenshot shows no known page", async () => {
    vi.mocked(scan.recognizeScreenshot).mockResolvedValueOnce({ ...gsfPage, lines: gsfPage.lines.slice(1) });
    renderBoth();

    fireEvent.paste(document, { clipboardData: { files: [image()] } });

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This is not a screenshot of the Character Audit of the SIGMA Auth.",
    );
    expect(screen.getAllByRole("alert")).toHaveLength(1);
    expect(api.tickCharacters).not.toHaveBeenCalled();
  });

  it("should say when a pasted screenshot belongs to a step that is already done", async () => {
    vi.mocked(scan.recognizeScreenshot).mockResolvedValueOnce(gsfPage);
    renderScan({ ...item, step: "sigma_charlink" });

    fireEvent.paste(document, { clipboardData: { files: [image()] } });

    expect(await screen.findByRole("alert")).toHaveTextContent("This screenshot belongs to a step that is already done.");
    expect(api.tickCharacters).not.toHaveBeenCalled();
  });

  it("should reject a screenshot of another page", async () => {
    vi.mocked(scan.recognizeScreenshot).mockResolvedValueOnce({ ...gsfPage, lines: gsfPage.lines.slice(1) });
    renderScan();

    await userEvent.upload(screen.getByLabelText("Screenshot of the GSF Auth"), image());

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This is not a screenshot of the GSF Auth characters page.",
    );
    expect(api.tickCharacters).not.toHaveBeenCalled();
  });

  it("should not call the API when nothing new was found", async () => {
    vi.mocked(scan.recognizeScreenshot).mockResolvedValueOnce({ ...gsfPage, lines: [gsfPage.lines[0]] });
    renderScan();

    await userEvent.upload(screen.getByLabelText("Screenshot of the GSF Auth"), image());

    expect(await screen.findByRole("status")).toHaveTextContent("0 of 3 characters found");
    expect(api.tickCharacters).not.toHaveBeenCalled();
  });

  it("should show the error of a failed scan", async () => {
    vi.mocked(scan.recognizeScreenshot).mockRejectedValueOnce(new Error("Worker failed"));
    renderScan();

    await userEvent.upload(screen.getByLabelText("Screenshot of the GSF Auth"), image());

    expect(await screen.findByRole("alert")).toHaveTextContent("Worker failed");
  });

});
