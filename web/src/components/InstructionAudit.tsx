import { useState } from "react";
import { ApiError, auditInstructions } from "../api";
import { instructionAuditCopy } from "../instructionAuditCopy";
import { useI18n } from "../i18n";
import type { InstructionAuditReport } from "../types";

const sources = [
  "AGENTS.md",
  "CLAUDE.md",
  ".claude/rules/sdad.md",
  "GEMINI.md",
  ".agents/rules/sdad.md",
  ".github/copilot-instructions.md",
  ".cursor/rules/spec-driven-ai-development.mdc",
  ".windsurf/rules/sdad.md",
  ".clinerules/sdad.md",
  "AI-SESSION-INSTRUCTIONS.md",
];
type AuditError = "missing" | "unavailable" | "changed" | "unsupported";

export function InstructionAudit({ projectRoot }: { projectRoot: string }) {
  const { locale } = useI18n();
  const c = instructionAuditCopy[locale];
  const [path, setPath] = useState(sources[0]);
  const [busy, setBusy] = useState(false);
  const [report, setReport] = useState<InstructionAuditReport | null>(null);
  const [error, setError] = useState<AuditError | null>(null);

  async function review() {
    setBusy(true);
    setError(null);
    setReport(null);
    try {
      const result = await auditInstructions(projectRoot, path);
      if (result.project_root !== projectRoot || result.path !== path) {
        setError("changed");
      } else if (result.schema_version !== 1 || result.advisory_only !== true
        || !Array.isArray(result.findings) || !Number.isSafeInteger(result.finding_count)
        || result.finding_count < result.findings.length
        || result.truncated !== (result.finding_count > result.findings.length)) {
        setError("unavailable");
      } else {
        setReport(result);
      }
    } catch (reason) {
      const code = reason instanceof ApiError ? reason.code : "";
      if (code === "instruction_audit_missing") setError("missing");
      else if (code === "instruction_audit_project") setError("changed");
      else if (code === "unsupported_contract") setError("unsupported");
      else setError("unavailable");
    } finally {
      setBusy(false);
    }
  }

  let status = "";
  if (busy) status = c.running;
  else if (error) status = c[error];
  else if (report) status = report.finding_count ? `${c.count} · ${report.finding_count}` : c.empty;

  return <section className="instruction-audit" aria-label={c.title}>
    <h2>{c.title}</h2>
    <p>{c.description}</p>
    <div className="instruction-audit-controls">
      <label>{c.file}
        <select value={path} disabled={busy} onChange={event => {
          setPath(event.target.value);
          setReport(null);
          setError(null);
        }}>
          {sources.map(source => <option key={source}>{source}</option>)}
        </select>
      </label>
      <button type="button" disabled={busy} onClick={() => void review()}>{c.run}</button>
    </div>
    <p role="status">{status}</p>
    {report?.project_rules_status === "preserved" && <p className="project-rules-note">{c.rulesPreserved}</p>}
    {report?.project_rules_status === "empty" && <p className="project-rules-note">{c.rulesEmpty}</p>}
    {report?.project_rules_status === "malformed" && <p className="project-rules-note">{c.rulesMalformed}</p>}
    {report?.overlapping_rule_files && report.overlapping_rule_files.length > 1 && (
      <p className="project-rules-note">{c.overlapWarning}: <code>{report.overlapping_rule_files.join(", ")}</code></p>
    )}
    {report && report.findings.length > 0 && <ol className="instruction-audit-findings">
      {report.findings.map(finding => <li key={`${finding.line}:${finding.rule}`}>
        <strong>{c.line} {finding.line} · <code>{finding.rule}</code></strong>
        <p>{finding.reason}</p><p><b>{c.suggestion}</b> · {finding.suggestion}</p>
      </li>)}
    </ol>}
    {report?.truncated && <p>{c.limited}</p>}
  </section>;
}
