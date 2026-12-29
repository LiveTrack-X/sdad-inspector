export type IdentityMatch = "matched" | "changed" | "unknown";
export interface VerificationReceipt {
  schema: "sdad.verification-receipt";
  version: 1;
  id: string;
  packet: string;
  requirement: string;
  scope: string;
  cwd: string;
  command: { argv: string[]; python_version: string; platform: string };
  started_at: string;
  ended_at: string;
  outcome: "passed" | "failed" | "timeout" | "start_failed" | "interrupted";
  exit_code: number | null;
  source_stability: "stable" | "changed" | "unknown";
  sources: Array<{ path: string; before: { sha256: string; size: number } | null; after: { sha256: string; size: number } | null; error: string | null }>;
  log: { path: string; sha256: string; bytes: number; total_bytes: number; truncated: boolean; complete: boolean };
  limits: string[];
}
export type EvaluationReason = "state" | "reader" | "criterion" | "packet" | "plan" | "run" | "spec" | "sources" | "log" | "measurement";
export type Evaluation =
  | { status: "unverified"; reason: EvaluationReason }
  | {
      status: "target_met" | "target_missed" | "guard_failed";
      spec: string;
      line: number;
      principle: string;
      metrics: Array<{
        name: string;
        op: "<=" | ">=" | "=";
        target: string;
        baseline: string | null;
        observed: string;
        met: boolean;
      }>;
    };

export interface ReceiptObservation {
  evaluation?: Evaluation;
  path: string;
  receipt: VerificationReceipt | null;
  source_match: IdentityMatch;
  log_match: IdentityMatch;
  sources: Array<{ path: string; match: IdentityMatch; reason: string | null }>;
  error: string | null;
}
export interface VerificationReceipts {
  project_root: string;
  packet: string | null;
  read_at: string;
  receipts: ReceiptObservation[];
  truncated: boolean;
}

interface VerificationRoute {
  version: 1;
  project_root: string;
  packet: string | null;
  validation_for: string | null;
  validation_relation: "matched" | "mismatch" | "unknown";
  read_at: string;
  revision: string;
}

export interface VerificationReceiptList extends VerificationRoute {
  offset: number;
  total: number;
  next_offset: number | null;
  paths: string[];
}

export interface VerificationReceiptInspection extends VerificationRoute {
  observation: ReceiptObservation;
}
