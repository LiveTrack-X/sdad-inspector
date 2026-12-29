# SDAD Integration Contract

Status: Active
Updated: 2026-12-13

## Project Attachment Contract

Point Inspector at a repository root containing a readable `sdad-state.yaml`
using SDAD state schema 1 or 2. The declared `active_spec` is the normative
document entrypoint. Inspector also reads the conventional TODO and findings
ledgers, an existing declared handoff, and Markdown paths in `routed_docs` through
bounded, repository-contained reads. These documents can be opened in the local
read-only viewer; availability is not verification or owner acceptance.

For a Standard state-v2 packet, keep `docs/INDEX.md` alongside the TODO ledger.
Doctor reports `path.missing` if the router is absent, even when it is not
listed in `routed_docs`. See the [sample project](../tests/fixture-projects/state-v2).

Inside the TODO ledger's `## Active Work` section, a project can optionally
identify the current work for display:

```markdown
- [ ] [packet:APP-001] [phase:Implement] [current] Implement the bounded change.
```

Only an open TODO whose packet ID equals `active_packet.id` and which declares
both `[current]` and one official `Plan|Route|Implement|Verify|Report` phase can
highlight the official loop. Missing, completed, invalid, or conflicting markers
remain undeclared/ambiguous. Packet status, Git, timestamps, TODO order, and TODO
counts are never mapped to a current phase. These optional markers are
Inspector presentation metadata, not additions to the SDAD state schema.

### Current-source presentation limits

Inspector parses the complete bounded TODO preview, without
an additional item-count cutoff. Fenced examples are not executable work;
explicit deferred headings also apply to their nested sections. Missing,
truncated, failed or stale reads do not establish exact totals or zero work.
Available prefix items may still be inspected with the incomplete-read limit.

Packet status remains the original declared value. The accompanying explanation
does not execute validations, verify an external condition or confirm owner
acceptance. Doctor checks repository structure; a clean Doctor report never
stands in for the declared software checks. Incomplete, diagnostic or stale
Doctor observations must remain distinguishable from a current zero-finding
result in the UI and exported report. These are presentation fixes, not a new
snapshot, state schema or retroactive claim about released binaries.

If a rescan fails, its previous snapshot remains available as stale evidence,
with the original inspection identity, timestamp and findings. A successful
subsequent scan replaces it. The failure never creates a new successful result.

External design examples and their evidence limits are recorded in
[the dated workflow research note](WORKFLOW_RESEARCH.ko.md).

## SDAD 3.2.2 Coordination Profile

The optional **SDAD 3.x Coordination and Decision Trace Profile** remains a
document-only SDAD 3.2.2 protocol surface. When an inspected project activates
the profile, it routes these canonical documents through the existing
`sdad-state.yaml#routed_docs` list:

- `docs/sdad/playbooks/coordination-and-decision-trace.md`;
- `docs/implementation-notes.md`.

The conventional TODO and findings ledgers remain available through their
existing fixed paths. Inspector reads the routed profile and decision notes
with the same bounded, repository-contained Markdown reader used for every
other eligible document. This requires no new state schema, Doctor report
schema, Inspector snapshot schema, adapter capability, or project write.

Inspector treats lane metadata, decision origins, direct-impact references,
terminal results, reconciliation blocks, and Rule 5 lifecycle text as
human-readable repository evidence. It does not:

- allocate or validate packet, lane, decision, or finding IDs;
- infer that a dependency is satisfied or a result is integrated;
- turn a candidate into active scope or normative policy;
- infer evidence-ready, owner acceptance, release, or production readiness;
- provide locks, fencing, dispatch, scheduling, or automatic integration.

`Agent completed`, `Integrated locally`, and `Released` are coordination or
claim labels, not new `active_packet.status` values. Any future structured
projection of these documents requires a separate Inspector compatibility
packet, explicit parsing limits, no-write tests, and an independently versioned
snapshot contract. The canonical Markdown remains authoritative.

## Protocol Adapter Boundary

Inspector orchestration does not import the official SDAD engine, state reader,
document reader, or Rule 5 implementation directly. It resolves one explicit
`ProtocolAdapter` from the process-local registry and uses that adapter for:

1. engine authentication and version bounds;
2. Doctor invocation and raw report capture;
3. Doctor report normalization;
4. watched control paths and normalized state loading;
5. live evidence documents and development activity;
6. optional protocol-specific surfaces such as Rule 5 proposals.

The normalized snapshot records `protocol.adapter_id`, names, source paths,
capabilities, supported engine/report/state versions, and the canonical control
loop. The React renderer uses this metadata for visible engine and source labels;
it does not import adapter code or access the filesystem.

The built-in adapter is `official-sdad-3`. It is the only adapter shipped in the
published 0.0.5, 3.2.4 and 3.3.0 portable executables, with
the exact compatibility lane documented below. A source-mode host may install another adapter by subclassing
`sdad_inspector.protocols.ProtocolAdapter`, registering an already imported
instance, and selecting it explicitly:

```python
from sdad_inspector import inspect_project, register_protocol_adapter

adapter = MyOrganizationSdadAdapter()
register_protocol_adapter(adapter)
snapshot = inspect_project(
    project_root,
    engine_checkout,
    protocol_adapter=adapter.descriptor.adapter_id,
)
```

The equivalent CLI selector is `--protocol-adapter <adapter-id>`. Inspector has
no entry-point discovery, project-local plugin folder, state field, environment
variable, or routed-document instruction that imports adapter code. An inspected
repository therefore cannot expand execution authority. Unknown adapters and
unsupported engine versions fail closed before Doctor execution. Every new
adapter needs its own immutable engine identity, schema fixtures, no-write tests,
and bounded platform claims.

## Engine identities

Inspector 3.3.2 bundles the executable subset of the released Protocol tag in
`sdad_inspector/bundled_engine`. Inspector checks the release tag, commit and
digest for that layout before execution. Use `--sdad-checkout` for a supported
clean Git checkout or an authenticated full release tree.

| Engine | Annotated tag | Peeled commit | Release contract |
| --- | --- | --- | --- |
| SDAD 3.2.1 | `v3.2.1` | `1ec10141782c33e6c2ea8be641a7ef95206f10bd` | `https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.2.1` |
| SDAD 3.2.2 | `v3.2.2` | `cd1b1ddb3e6bcb19b531034742c7d67b4257768e` | `https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.2.2` |
| SDAD 3.2.3 | `v3.2.3` | `707cc8861df0340b2a2bb7c9761d3529ca387684` | `https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.2.3` |
| SDAD 3.2.4 | `v3.2.4` | `bd5dd30ca88fa4c2f234d0fcdd295ffaa1f15c2d` | `https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.2.4` |
| SDAD 3.3.0 | `v3.3.0` | `27384dc8cae0c2b2944e67c14ce870eaad379f98` | `https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.3.0` |
| SDAD 3.3.1 | `v3.3.1` | `0a757cf049414d52655e2b8ba3361a231cf6232f` | `https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.3.1` |
| SDAD 3.3.2 | `v3.3.2` | `b5f99ee3c704d9f21b7b41a45ca868aa58f329cb` | `https://github.com/LiveTrack-X/spec-driven-ai-development/tree/v3.3.2` |

The v3.3.2 annotated tag object is `eff03bcbaf965b51fce62aa6389c6301a81cb1c5`.
Its full normalized tree digest is `dff556640550b0aa51c896f17037cfec6a950ef7386266f93babef60866eb764`.
The bundled runtime digest is `62b489780e03f6416914aaf634d0a6b4752346bb758d50d2683bc5dd27d78f2c`.
The selected receipt reader uses this bundle's pure State v2 and measurement
functions even when a different Doctor is selected for historical inspection.
It authenticates the bundle before loading those functions. The application
never imports from the project or a user-selected engine.

The v3.3.1 annotated tag object is `baa771a14e816251ce9358d73f664f9df10b22c6`.
Its full normalized tree digest is `a023c6cc744373d600be15ec3cd3490d01fc0eea5ec4f65a5d50fd3bbe60df96`.
The bundled runtime has its own digest,
`5d7528b57a6a156ab6bd35e9960a65096d20574556c2e9c59072f22f0c9eae9d`.
(For v3.3.0, the annotated tag object is `358c9b2d65bff2c7bd056a3849155223f2ad44ec`,
full tree digest `d37736e35a01fc7a65857dad36f79bb033be5523ab3af3912a04d4054c3b9cea`,
runtime digest `64f89e065809df4eb003bb8e7d3502f6b7e054397246e29b24b784231dbf128c`.)
Golden reports come from clean released-tag checkouts or tag archives.

## Version And Schema Separation

- Doctor version, state schema, report schema and Inspector snapshot schema
  are independent contracts. The current snapshot schema is 2.
- All seven released engines recognize state schemas 1 and 2.
- Unguarded state-v1 and unguarded missing-state reports retain report schema 1.
- A matching `--require-version` guard or effective state v2 selects report schema 2.
- Report schema 2 includes `doctor_version` and `state_version`; report schema 1 does not.
- Exit 0 means the completed diagnostic does not fail under the selected strictness.
- Exit 1 means completed findings failed the selected strictness; it is not a CLI diagnostic error.
- Exit 2 means invocation/root/version diagnostics prevented a completed project inspection.

Inspector 3.3.2 matches its default bundled engine version. This
does not introduce state v3, change report/snapshot schemas, or relabel an older
selected engine. Native release builds require matching product and engine
versions as well as authenticated content. See [versioning](VERSIONING.md).

## Compatibility Fixture Set

Each of the seven engine versions has four baseline reports.

1. exit 0, valid state v1, unguarded, report schema 1;
2. exit 0, valid state v2, matching guard, report schema 2;
3. exit 1, missing state, unguarded, report schema 1;
4. exit 2, invalid guarded invocation, report schema 2.

Two extra strict cases for each 3.3.x engine bring the total to 34. Given a TODO missing
`## Active Work`, Doctor 3.3.0 through 3.3.2 return exit 1 with the finding
`todo.structure.missing-section` and name the exact heading. Restoring that
heading and rescanning returns exit 0 with zero findings on the fixture.
Inspector preserves the finding's project-relative path, evidence and suggested
remediation. File editing and project validation remain separate actions.

Only the machine-specific project root is normalized to `<PROJECT_ROOT>`.
The manifest records the source commit, release tag identity where applicable,
command shape, exit code and SHA-256 for each normalized report.

Recapture fixes Doctor's date dependency to `2026-07-15`, the golden projects'
declared state date. The live Inspector recovery test uses a disposable copy
with a current state date and checks the project tree before and after each scan.

Run `python scripts/validate_sdad_compatibility.py --runtime sdad_inspector/bundled_engine`
to validate all 34 frozen reports and replay the six bundled 3.3.2 reports.
Add `--sdad-repo <CHECKOUT> --recapture` to also verify all seven annotated
release tags and replay their 34 reports from a local Protocol repository.

Unsupported-state, version-mismatch, malformed/truncated JSON, unusual path,
and handoff relationship fixtures remain an explicitly deferred expansion for
the headless core; they are not silently claimed by this corpus.

## Snapshot Integration Decision

Inspector invokes the authenticated Doctor and combines its JSON with bounded,
read-only control-file metadata in Inspector-owned snapshot schema 2. Schema 2
adds the required `protocol` descriptor while preserving raw Doctor JSON and the
actual exit code as separate evidence. Inspector snapshot schema, Doctor report
schema, state schema, adapter version lane, and product version remain
independent contracts.

## Claim Boundary And Owner Gates

The frozen corpus checks Doctor's report contract. Runtime, viewer and package
results have their own checks. The optional instruction review in Rule 5 uses
the selected 3.3 engine to inspect one supported agent file in the open project.
It reports matching lines and wording suggestions. The service verifies the
selected project before reading the file. The owner chooses whether to adopt
a suggestion and separately authorizes protected actions.

Release, signing, publishing, and auto-fix/write remain owner gates. Doctor
green is structural evidence only and cannot satisfy those gates or grant owner acceptance.

## Optional interaction projection (Inspector 0.0.4)

Snapshot schema 2, state v2 and released Doctor remain unchanged. The live document
response can include an optional `interactions` member with independent
`schema_version: 1`; clients ignore unknown projection versions and retain raw
Markdown browsing. The canonical authoring specification is SDAD protocol
`docs/v4/INTERACTION-REPORT-CONTRACT.md` in released SDAD v3.2.3.

Opt in existing routed Markdown with `<!-- sdad-interactions:1 -->`, then use
top-level `sdad-interaction` JSON fences (version 1). The projection only reports
explicit request, interpretation, progress, decision and correction response
records, with source path/line/content digest and observation time. User request
sources, AI reports and Inspector observation are separate. No evidence tier,
active packet status, approval or owner acceptance is automatically upgraded.

Corrections use app-owned `/api/corrections` storage, protected by the existing
loopback session/Host/Origin checks. POST requires the exact current project root;
no inspected-project writes or arbitrary destination paths are supported. Requests are sealed before clipboard exposure; `sealed` means copy success is
unconfirmed. Sealed/copied requests are immutable, and only a successful
clipboard result advances the copy state. A new correction gets a new UUID and supersedes pointer.
Saving is explicit and independent of port. Active drafts share a limit of
40 records and 512 KiB across projects. [Archived records](CORRECTION_HISTORY.md)
do not count against that limit.
The byte limit is checked before replacement. An app-side OS file lock serializes
read-modify-write across instances/processes. Optional nonnegative `revision`
(default 0 for legacy rows) enables compare-and-save; a stale edit is rejected
without overwriting stored text. Successful edits increment it; identical retries
retain revision and history position. This storage revision is separate from the
requirement's `base_revision`. Same-page navigation retains unsaved text by exact
project/packet/request; reload persistence still requires explicit Save/Copy.
A conflicted edit can be continued with a new ID. A new correction uses explicit
selection or a unique supersedes leaf, never recopy timestamp/order.

Response matching requires project, packet, request, correction ID and baseline.
An applied/verification response can explicitly link `result_revision` to the
current updated requirement; older result revisions remain stale. Competing
records are conflicts, never timestamp-selected. Source failures clear the live
projection on refresh. Verification is always labeled as reported, with bounded
evidence source actions, never as independently executed by Inspector.

The manual flow is read report -> edit correction -> preview/copy -> user delivers
to their working agent -> agent writes response to existing authority -> re-scan.
Direct transport remains outside this release. The 0.0.4 package includes this manual flow; W5 participant evaluation remains incomplete.

Plan/task disclosures consume the existing bounded documents and local TODO
parser output only. Optional presentation fields retain the TODO's summary,
continuation body and one-based source line; they do not add a wire schema or
new repository authority. Cross-project documents never populate Plan details.
No background reads, project writes, inferred hidden plan or execution signals
are introduced by detail navigation.

## Plain item correction requests

Objective and TODO correction copy is a local text-composition action, separate
from the optional exact-ID interpretation-correction protocol. It includes the
selected project/packet, source location, observed source identity, original item
and user text. It never assigns an inferred request ID to an arbitrary TODO or
claims response linkage, receipt, application, validation or project mutation.
Current readable same-project source evidence is required for copy. Drafts are
isolated by project, packet, item and source revision and retained only within
the page session. No endpoint, polling loop, state schema or write authority is added.

## Optional bounded evidence workflow

Document paging is an explicit read through the selected authenticated engine's
existing context helper. `POST /api/documents/page` binds the selected project,
current route and source SHA-256. Continuations require that digest; a changed
source preserves the displayed page and requires an explicit restart. Older
engines without the helper report unsupported capability. Files remain limited
to 1,000,000 bytes, pages to 500 lines/50,000 serialized bytes; the UI requests
100 lines. Page-local Markdown does not establish whole-document task counts.
Optional ledger completeness flags distinguish bounded counts from full totals.

`POST /api/verification-receipts` reads explicitly routed optional receipts.
In Inspector 3.3.2, the selected-record endpoint can also report a
[measured criterion](VERIFICATION_RECEIPTS.md#measured-criteria) using that
record's declared SPEC and retained output. The list, legacy batch, Doctor
report, State v2 and acceptance remain independent of this comparison.
The [receipt contract](VERIFICATION_RECEIPTS.md) owns recording, bounds and claim
limits. Inspector does not execute the recorded command. Recorded outcomes,
current source identity and retained log identity are separate observations;
none changes State v2, Doctor output, completion or acceptance.

`POST /api/resume-comparison` binds project and (for saving) inspection ID.
It stores only bounded metadata from completed coherent Inspector snapshots in
an app-owned SQLite database beside preferences, outside the inspected project.
Enable and baseline replacement are explicit; later successful observations
retain the baseline. The response contains the current project only. Failed,
diagnostic or stale inspections do not replace the saved observation. Metadata
includes objective/status/gates/pointers and source hashes, never document
bodies. Up to eight projects and 192 KiB of serialized observation data are
retained; SQLite allocation can exceed that logical payload limit. Clear-current
and clear-all controls are explicit. A new browser origin or port does not lose
the stored baseline. Comparisons do not reactivate work or grant permission.
