import type { verificationCopy } from "./verificationCopy";
import type { ReceiptObservation } from "./verificationReceipts";

const reasonKeys = {
  receipt_source_incomplete: "reasonIncompleteSource",
  changed_during_run: "reasonChangedDuring",
  declared_bytes_match: "reasonMatched",
  changed_since_run: "reasonChangedSince",
  source_unreadable_unsafe_or_over_budget: "reasonUnreadable",
} as const;

export function explainVerificationReason(reason: string, copy: (typeof verificationCopy)["en"]): string {
  const key = Object.prototype.hasOwnProperty.call(reasonKeys, reason) ? reasonKeys[reason as keyof typeof reasonKeys] : null;
  return key ? copy[key] : copy.reasonOther;
}

export function sourceObservations(entry: ReceiptObservation, copy: (typeof verificationCopy)["en"]) {
  const { receipt, sources, source_match } = entry;
  const notes: string[] = [];
  if (receipt?.source_stability === "changed") notes.push(copy.duringRun);
  if (receipt?.source_stability === "unknown" || receipt?.sources.some(source => source.error)) {
    notes.push(copy.unknownRun);
  }

  // The aggregate prioritizes changes over unknowns. A change during the run
  // also counts as "changed", but supplies no comparison with the current file.
  const duringOnly = source_match === "changed"
    && sources.some(source => source.reason === "changed_during_run")
    && !sources.some(source => source.match === "changed" && source.reason !== "changed_during_run");
  const current = duringOnly ? "unknown" : source_match;
  if (current === "changed" && sources.some(source => source.match === "unknown" || source.reason === "changed_during_run")) {
    notes.push(copy.someUncompared);
  }
  return { current, notes };
}
