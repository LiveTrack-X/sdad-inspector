import { act, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { I18nProvider } from "../i18n";
import { snapshotFixture } from "../test/fixture";
import type { Snapshot } from "../types";
import { Rule5View } from "./Rule5View";

const projectRoot = snapshotFixture.project.root;
const snapshot: Snapshot = {
  ...snapshotFixture,
  engine: { ...snapshotFixture.engine, doctor_version: "3.3.0", release_tag: null },
};
function surface(value = snapshot) {
  return <I18nProvider><Rule5View data={null} snapshot={value} /></I18nProvider>;
}
const report = {
  schema_version: 1, advisory_only: true, project_root: projectRoot, path: "CLAUDE.md",
  finding_count: 3, truncated: true,
  findings: [{ line: 4, rule: "repeat-work", reason: "Original reason", suggestion: "Original suggestion" }],
};
function response(payload: unknown, status = 200) {
  return new Response(JSON.stringify(payload), { status });
}

describe("on-demand instruction review", () => {
  it("reads only the chosen adapter on request and preserves the advisory's line, count and limit", async () => {
    const fetch = vi.spyOn(globalThis, "fetch").mockResolvedValue(response(report));
    render(surface());
    fireEvent.change(screen.getByRole("combobox", { name: "Instruction file" }), { target: { value: "CLAUDE.md" } });
    expect(fetch).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Review file" }));
    expect(await screen.findByText(/Original suggestion/)).toBeVisible();
    expect(screen.getByText("Original reason")).toBeVisible();
    expect(screen.getByText(/Line 4/)).toBeVisible();
    expect(screen.getByText("Patterns found · 3")).toBeVisible();
    expect(screen.getByText("Only the first matches are shown.")).toBeVisible();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(fetch).toHaveBeenCalledWith("/api/instruction-audit", expect.objectContaining({
      method: "POST", body: JSON.stringify({ project_root: projectRoot, path: "CLAUDE.md" }),
    }));
  });

  it.each(["3.3.1", "3.3.2"])("distinguishes a missing file from no matching patterns after retry on %s", async (version) => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(response({ error: { code: "instruction_audit_missing" } }, 404))
      .mockResolvedValueOnce(response({
        ...report,
        path: ".agents/rules/sdad.md",
        findings: [],
        finding_count: 0,
        truncated: false,
        project_rules_status: "preserved",
        overlapping_rule_files: [".agents/rules/sdad.md", "AGENTS.md"],
      }));
    render(surface({ ...snapshot, engine: { ...snapshot.engine, doctor_version: version } }));
    fireEvent.change(screen.getByRole("combobox", { name: "Instruction file" }), { target: { value: ".agents/rules/sdad.md" } });
    fireEvent.click(screen.getByRole("button", { name: "Review file" }));
    expect(await screen.findByText("This instruction file is missing. Select another file.")).toBeVisible();
    expect(screen.queryByText("No matching instruction patterns in this file.")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Review file" }));
    expect(await screen.findByText("No matching instruction patterns in this file.")).toBeVisible();
    expect(screen.getByText(/Custom project-rules block detected/)).toBeVisible();
    expect(screen.getByText(/Duplicate context warning/)).toBeVisible();
    expect(screen.getByText(".agents/rules/sdad.md, AGENTS.md")).toBeVisible();
  });

  it("discards a late report when changing project", async () => {
    let resolve!: (response: Response) => void;
    vi.spyOn(globalThis, "fetch").mockImplementation(() => new Promise<Response>(done => {resolve = done;}));
    const page = render(surface());
    fireEvent.click(screen.getByRole("button", { name: "Review file" }));
    page.rerender(surface({ ...snapshot, project: { ...snapshot.project, root: "other-project" } }));
    await act(async () => resolve(response({ ...report, path: "AGENTS.md" })));
    expect(screen.queryByText("Original reason")).toBeNull();
    expect(screen.getByRole("button", { name: "Review file" })).toBeEnabled();
  });

  it.each([
    snapshotFixture,
    { ...snapshot, inspection_status: "stale" },
    { ...snapshot, protocol: { ...snapshot.protocol, adapter_id: "custom" } },
  ])("omits the action when the current engine or inspection cannot run the review", value => {
    const fetch = vi.spyOn(globalThis, "fetch");
    render(surface(value));
    expect(screen.queryByRole("button", { name: "Review file" })).toBeNull();
    expect(fetch).not.toHaveBeenCalled();
  });
});
