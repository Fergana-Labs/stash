import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { exportPageAsPdf, waitForTask } from "@/lib/integrations";
import ExportDeckButton from "./ExportDeckButton";

vi.mock("@/lib/integrations", () => ({
  exportPageAsPdf: vi.fn(),
  waitForTask: vi.fn(),
}));

it("starts a PDF export directly from a fixed-aspect deck", async () => {
  vi.mocked(exportPageAsPdf).mockResolvedValue({ task_id: "pdf-task" });
  vi.mocked(waitForTask).mockRejectedValue(new Error("Export interrupted"));
  render(<ExportDeckButton pageId="deck" contentType="html" layout="fixed-aspect" />);

  expect(screen.getAllByRole("button")).toHaveLength(1);
  fireEvent.click(screen.getByRole("button", { name: "Download PDF" }));

  expect(await screen.findByText("Export interrupted")).toBeInTheDocument();
  expect(exportPageAsPdf).toHaveBeenCalledWith("deck");
  expect(waitForTask).toHaveBeenCalledWith("pdf-task");
});
