# Split Inspector UI System

Status: Active implementation inventory

## Layout

- Command bar: 62 px minimum height with a 27 px product logo.
- Desktop workspace: Repository defaults to 280 px and Inspector to 320 px.
  Overview takes the remaining space, with a 360 px minimum. The two 6 px
  separators support dragging and keyboard adjustments. Double-click a
  separator or press Home while it has focus to reset that side.
- At 1180 px or narrower, Inspector becomes a drawer. At 760 px or narrower,
  Repository also becomes a dismissible panel and Overview remains primary.
  The bottom provenance bar uses 39 px on desktop and 36 px at this narrow size.
- Pane widths and re-scan mode are [origin-local preferences](LOCALIZATION.md#preference-storage-boundary).

## Light theme tokens

| Role | Value |
| --- | --- |
| canvas | `#f7f9fc` |
| surface | `#ffffff` |
| subtle surface | `#f2f5f9` |
| ink | `#10213f` |
| secondary ink | `#526176` |
| divider | `#d8dee8` |
| cobalt | `#0b64d8` |
| cobalt wash | `#eaf3ff` |
| verified | `#24893e` |
| stopped | `#b86400` |
| error | `#d21f2b` |
| focus ring | `0 0 0 3px rgba(11, 100, 216, .18)` |

Typography uses `Inter`, `Segoe UI`, system sans-serif fallbacks. Paths, packet
IDs, commands, and JSON use `"SFMono-Regular", Consolas, monospace`. The base
body size is 15 px on desktop and 16 px at 760 px or narrower. The active
packet heading scales between 19 and 23 px.

## Components And States

- `CommandBar`: app identity, current root, adapter-supplied engine label,
  re-scan, reveal, copy, overflow, and an explicit product-update check. The
  path and engine label are shrink-safe and secondary action labels collapse
  before they can overlap. Re-scan exposes busy state and result announcement.
- `UpdateNotice`: compact checking/downloading/progress/ready/countdown/apply/
  success/error states. The verified-ready state defaults to automatic restart
  but keeps Update now and Later controls visible.
- `RepositoryTree`: filter input, expandable groups, selection, counts, status
  text, keyboard arrow navigation, empty-filter message. Full label/value text
  remains available through titles; at a resized pane width of 310 px or less,
  values move below labels instead of colliding.
- `Overview`: the active packet and objective come first, followed by request
  interpretation and current work. Resume comparison and verification records
  precede the Doctor summary. Git and handoff history starts collapsed.
  Validation declarations are marked as not executed.
- **Measured criteria** appear after the reader inspects a selected
  `eval:ID` record. Keep the command outcome visible alongside the decision
  principle, SPEC location, goal and required conditions. Show a missing
  baseline explicitly. A failed required condition takes precedence over
  a met goal. Explain why a result is unverified when evidence is incomplete.
  Compare the two selected observations at their respective read times.
  See [measured criteria](VERIFICATION_RECEIPTS.md#measured-criteria).
- Rule 5 shows **Review agent instructions** in `InstructionAudit` after a
  completed inspection with the official SDAD 3 adapter and Doctor 3.3.0–3.3.2.
  Selecting one of the ten paths in the menu does not read the file.
  **Review file** requests an advisory check of that one file (UTF-8, up to
  50,000 bytes). Show the total count and the first 100 matches with line,
  rule, reason and suggestion. Flag omitted matches and distinguish a missing
  or unreadable file from zero matches. If other rule paths overlap, show
  their names and leave the selected file and Doctor result unchanged.
- `DevelopmentFlow`: a compact exact `Plan → Route → Implement → Verify →
  Report` orientation rail followed by one plain-language current-situation
  statement and a four-row Now / Reason / Caution / Next Check evidence stack.
  Each reasoning row opens its bounded source and distinguishes declared,
  observed, structurally verified, and unknown facts. The rail is never a
  progress meter: only an explicit matching open TODO with `[current]` and one
  consistent `[phase:...]` marker receives the cobalt current treatment.
  Active packet/current TODO, bounded evidence documents, conditional
  Gate/Handoff branches, and the secondary worktree lens remain available below
  the primary explanation. Green remains reserved for verified evidence.
- `DocumentViewer`: bounded Markdown content, routed-document navigation, safe
  image fallbacks, and no HTML/script or automatic remote-image execution.
- `EvidenceView`: provenance metadata followed by the same bounded evidence
  body. In-memory Doctor/snapshot evidence uses scrollable JSON, state uses
  verbatim YAML, and Markdown reuses `DocumentViewer` rendering safety.
- `InspectorPane`: Inspector/Raw JSON tabs, selected field provenance, owner
  gates, safe actions, copy feedback. Long owner-gate names and unobserved
  status text use two explicit rows so neither column can overlap the other.
- `StatusBar`: Doctor/report/state versions, exit code, inspected time, lock.
- `ProjectDialog`: canonical path input and explicit open action.
- `StateSurface`: loading, unsupported/error, stale, no state, and retry.

Phosphor is the UI control icon family; the generated logo is an app brand asset
and the 3.3 poster appears only in the README. Neither is a
control icon. State never relies on color alone. All
interactive elements expose a visible focus indicator and accessible name.

## Request and correction surface

Overview and Development Flow share a request selector, attributed request,
interpretation and requirement/decision reports. The paired reports use two
columns where space permits and stack on narrow screens. Users can preview,
save and copy request corrections. [Saved corrections](CORRECTION_HISTORY.md)
survive reload in Inspector storage. Prepared or copied records are read-only
and can be superseded. History distinguishes copy and AI-report stages from
verification or acceptance.

Objective and TODO corrections are separate. Their disclosures preview the
selected source and proposed change. Text survives workspace navigation, not
a full page reload. Missing or stale evidence disables copy and carry-forward;
copying does not confirm delivery.

## Plan and task detail access

The packet TODO separates current markers, other open entries, checked entries,
and explicitly deferred work. Open entries keep source order without selecting
an execution priority. Known packet deferral still groups preserved open entries
as deferred when the TODO observation is incomplete; counts remain unknown.
The original task text, detail and source access remain unchanged.

Verification comparisons retain two explicitly inspected observations with
separate timestamps and limits. The responsive table keeps field labels and
original evidence access available at narrow widths. A missing resume baseline
is explained only after a successful read for the current project and inspection;
loading and errors never imply absence or trigger a baseline save.

The Plan label is a keyboard-operable disclosure in the existing orientation
rail. It opens a center-pane section with the declared objective, explicitly
Plan-tagged work and bounded connected documents. Source previews use the same
Markdown renderer and open the full central reader on request. The selected
detail does not change `aria-current`, evidence status or execution meaning.
TODO summaries expand inline to reveal continuation/child lines, declared
status/stage, source section and line. The remaining-work heading opens the full
TODO from both Overview and Development Flow. Native disclosures retain visible
focus and use the existing light/dark tokens and narrow-width wrapping.
