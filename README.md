![SDAD Inspector 3.3.2 · Read-only viewer, Doctor and measured results](web/public/sdad-inspector-banner.png)

> **Languages:** **[English](README.md)** | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

# SDAD Inspector

<!-- inspector-source-version -->Source version: `v3.3.2`<!-- /inspector-source-version -->

[![Cross-platform checks](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml/badge.svg)](https://github.com/LiveTrack-X/sdad-inspector/actions/workflows/cross-platform.yml)
[![Latest release](https://img.shields.io/github/v/release/LiveTrack-X/sdad-inspector?label=release)](https://github.com/LiveTrack-X/sdad-inspector/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-LiveTrack--X-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/LiveTrack-X)

**SDAD Inspector** is a read-only desktop and browser viewer for AI-assisted development. Open a project folder to compare the original request with the active SPEC, outstanding tasks and recorded checks. Inspector leaves the project untouched and never runs the validation commands it declares.

[Download 3.3.2](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.2) · [SHA256SUMS](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SHA256SUMS) · [Release notes](docs/releases/v3.3.2.md) · [SDAD user guide](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/v3.3.2/docs/user-guide.md)

## How to read an SDAD project

**SDAD** stands for **SPEC-Directed AI Development**. It records the desired outcome, scope, evidence and decisions in the repository. Inspector 3.3.2 bundles the authenticated Doctor runtime from [SDAD Protocol 3.3.2](https://github.com/LiveTrack-X/spec-driven-ai-development/releases/tag/v3.3.2) for offline inspection.

**New in 3.3.2** · Open **Read verification records → Inspect record** to see [measured criteria](docs/VERIFICATION_RECEIPTS.md#measured-criteria). Compare an observed value with its goal and check the conditions that must hold. The recorded command result stays visible.

**What changed in 3.3?** Specify a result someone can observe, why it matters and what the agent may access. Let the agent choose tools within those limits. When changing instructions, compare the outcomes on the same representative task. Keep independent review where the risk or acceptance criteria call for it.

Suppose the request is “Export only the selected orders to CSV.” Follow it through the five stages.

| Stage | What to look for |
| --- | --- |
| Plan | Select two orders. The CSV should contain exactly those two orders. |
| Route | Find the export requirement in the active SPEC and the files and tests in scope for the current unit of work, called a packet. |
| Implement | Compare the current TODO with changed paths. Git alone cannot explain the changes. |
| Verify | Look for a recorded test that checks the order IDs and row count in the exported file. |
| Report | Summarize the result and any remaining risk so the owner can decide whether to accept the work. |

An **owner gate** requires approval before a protected action. Use a **handoff** when another person or session needs to continue the work.

### Three things to try in 3.3

- **Follow a Doctor warning.** If a required TODO heading such as `## Active Work` is missing, Doctor names it and suggests a remedy. Open the source when available, make the correction in your editor and choose **Re-scan**. A clean structural check still leaves the CSV behavior to verify. Choose **Read verification records** to inspect linked test results.
- **Review an agent instruction file.** After inspection, open **Rule 5 proposals → Review agent instructions**, choose one installed file such as `AGENTS.md` and select **Review file**. This works even with zero rule candidates. The audit flags selected English and Korean phrases with a line number, reason and suggestion. Review each match in context. Suggestions leave Doctor results and approvals unchanged.
- **Request a correction.** At the packet objective or an expanded TODO, select **Ask about or change this item**. Describe the change and check the source and original text. Check any approval requirements separately in the Inspector pane. Copy the request to share it yourself.

> **To export a rule proposal**, choose an active finding about a recurring problem or a high-risk failure. Complete the required fields, including the cause, control and regression check. Choose **Extract rule**, review and confirm the exact Markdown preview, then **Save local .md** outside the project. Adoption is a separate owner decision.

> **The 3.3.2 portable executables are unsigned and have no notarization.** Verify the archive before running it. Follow your organization’s software policy if it blocks unsigned apps.

## Start in three minutes

You do not need to install Python or Node.js on the destination computer. Every
archive contains a **single portable executable** with the runtime,
UI, and authenticated SDAD 3.3.2 engine embedded.

1. Open the [`v3.3.2` release](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.2).
2. Download the archive for your machine and `SHA256SUMS`.
3. Verify the archive hash using the command below.
4. Extract and run the only executable in the archive.
5. Choose a project root containing `sdad-state.yaml` when prompted.

| Computer | Download | Executable inside |
| --- | --- | --- |
| Windows x64 | [`SDAD-Inspector-3.3.2-windows-x64.zip`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-windows-x64.zip) | `SDAD-Inspector.exe` |
| macOS Apple Silicon | [`SDAD-Inspector-3.3.2-macos-arm64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-macos-arm64.tar.gz) | `SDAD-Inspector` |
| Linux x64 | [`SDAD-Inspector-3.3.2-linux-x64.tar.gz`](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/SDAD-Inspector-3.3.2-linux-x64.tar.gz) | `SDAD-Inspector` |

**Linux x64** · The 3.3.2 portable archive requires glibc 2.43 or later. It ran on Ubuntu 26.04.1. On Ubuntu 24.04, use [browser or CLI mode from source](docs/CROSS_PLATFORM.md#linux-compatibility).

Do not assume that an architecture missing from this table, such as Intel macOS,
is covered by the published evidence. Source execution may work, but that is not
the same claim as a released and smoke-tested portable asset.

### Verify the archive

Windows PowerShell, with the archive and `SHA256SUMS` in the same folder:

```powershell
$archive = Get-Item .\SDAD-Inspector-3.3.2-windows-x64.zip
$expected = (Select-String .\SHA256SUMS -Pattern $archive.Name).Line.Split()[0]
$actual = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
$actual -eq $expected
```

The final result must be `True`.

macOS:

```bash
grep 'macos-arm64' SHA256SUMS | shasum -a 256 -c -
```

Linux:

```bash
grep 'linux-x64' SHA256SUMS | sha256sum -c -
```

If macOS or Linux reports that the extracted file is not executable, add
permission to that file only:

```bash
chmod +x ./SDAD-Inspector
./SDAD-Inspector /path/to/your-project
```

On Windows, double-click the EXE or pass a project path explicitly:

```powershell
.\SDAD-Inspector.exe "C:\path\to\your-project"
```

### Startup behavior in the current source

Inspector opens its own window first. If a previously opened project still
exists, the newest one is loaded automatically. On first use, the Inspector UI
appears and then shows its in-app project chooser; the operating-system folder
picker opens only after you select **Browse**. You can always switch projects
from the folder control in the command bar.

## Reading the interface

![A successful command with one missing row fails a required condition in Inspector 3.3.2](docs/assets/sdad-inspector-overview-en.png)

*Inspector 3.3.2 shows a synthetic JSON export. The command succeeded and the output shrank from 9 bytes to 5. One row was lost, so the required condition failed.*

- **Overview** — compare the original request and the agent's interpretation when recorded. Expand a current, other open, checked or deferred TODO to inspect its details and source.
- **Verification and resume** — select two inspected records to compare them. To compare later scans against a starting point, explicitly save a resume baseline. Subsequent scans preserve it until you replace or clear it.

- **Command bar** — shows the project and selected engine, and provides Manual or
  AUTO 15s refresh, reveal-in-folder, path copy, language, theme, and 90–150%
  UI-scale controls. `Ctrl/Cmd` + `+`, `-`, or `0` also changes or resets scale;
  the default is 110%.
- **Repository pane** — opens state, active SPEC, active packet, TODO,
  development flow, Rule 5 proposal, routed documents, and findings.
- **Work area** — brings together the packet objective and status, remaining and
  completed TODOs, observed changed paths, recent commits, and handoffs.
- **Development flow** — shows the official
  `Plan → Route → Implement → Verify → Report` loop and keeps owner gates and
  handoffs conditional. An explicitly marked current TODO highlights only its
  declared official phase. Referenced evidence documents can be opened in the
  bounded read-only viewer.
- **Inspector pane** — explains the authority source, observed value, original
  path, inspection time, related findings, and safe read-only actions for the
  selected value.
- **Evidence entries** — keep provenance metadata first, then show the bounded
  source body directly below it. Doctor and snapshot evidence use formatted
  JSON, state uses verbatim YAML, and repository Markdown uses the safe document
  renderer.

Git changes and commits are observation evidence. Inspector does not guess why
a file changed, who caused it, which phase caused it, or a synthetic completion
percentage.

## Which SDAD projects can it inspect?

Inspector can attach to a product repository that follows
[SDAD Protocol](https://github.com/LiveTrack-X/spec-driven-ai-development) and
has `sdad-state.yaml` at its root. It is not limited to inspecting the SDAD
framework repository itself.

| Contract | 3.3.2 |
| --- | --- |
| Bundled runtime | SDAD Protocol `3.3.2`, release commit `b5f99ee` |
| Built-in protocol adapter | `official-sdad-3` |
| Doctor compatibility fixtures | 34 reports from releases 3.2.1–3.2.4 and 3.3.0–3.3.2 |
| SDAD state schema | 1, 2 |
| Doctor report schema | 1, 2 |
| Inspector snapshot schema | 2 |
| Project entrypoint | root `sdad-state.yaml` |
| Intent and authority | the single `active_spec` declared by state |

### Inspector and the SDAD engine are separate

The renderer and loopback service do not directly interpret the file rules of a
specific SDAD version. An explicitly selected **protocol adapter** authenticates
the engine, invokes Doctor, normalizes report/state schemas, selects control
paths and evidence documents, and exposes optional Rule 5 behavior through
Inspector snapshot schema 2. The UI also requests bounded documents and optional records from the loopback service.

The 3.3.2 source ships its authenticated Doctor runtime. For a historical comparison, pass `--sdad-checkout /path/to/checkout` to a source inspection command and select an authenticated 3.2.1–3.2.4 or 3.3.0–3.3.1 checkout. The snapshot records the engine actually used.

Source-mode hosts can implement `ProtocolAdapter`, register an already imported
instance with `register_protocol_adapter(...)`, and select it through
`--protocol-adapter <adapter-id>` or the Python API. There is no project-local
plugin discovery, entry-point discovery, environment-variable loader, or state
field that imports adapter code from the inspected repository. Unknown adapters
fail closed before Doctor execution.

See the public extension contract and minimal example in
[`docs/SDAD_INTEGRATION_CONTRACT.md`](docs/SDAD_INTEGRATION_CONTRACT.md).

### Recommended repository shape

```text
your-project/
├─ sdad-state.yaml              # execution state Inspector reads first
├─ SPEC/
│  └─ SPEC-COMPLETE.md          # current intent selected by state
├─ docs/
│  ├─ INDEX.md                  # document router required by Doctor for this example
│  └─ TODO-Open-Items.md        # current packet TODO
├─ review-findings.md           # open findings
└─ ...your product source and tests
```

Keep all four documents in the [example project](tests/fixture-projects/state-v2), including [docs/INDEX.md](tests/fixture-projects/state-v2/docs/INDEX.md). Adapt the date, objective, paths and check in this sample `sdad-state.yaml` to your project.

```yaml
version: 2
updated: 2026-12-13
scale: standard
execution_scope: packet
active_spec: SPEC/SPEC-COMPLETE.md
active_packet:
  id: APP-001
  objective: Export only the selected orders to CSV.
  status: in_progress
validation_for: APP-001
owner_gates: []
validation:
  - command: python -m unittest tests.test_export
    proves: The CSV contains exactly the selected order IDs and row count.
routed_docs:
  - docs/TODO-Open-Items.md
  - review-findings.md
```

### Show the current task and stage

Keep both required headings in `docs/TODO-Open-Items.md` and use the same packet ID.

```markdown
## Active Work

- [ ] [packet:APP-001] [phase:Implement] [current] Filter CSV rows by selected order IDs.

## Release / Production Readiness

No release is planned.
```

The `[current]` and `[phase:…]` markers are optional display hints. Inspector highlights a stage only on a complete TODO read when the open, non-deferred current items for the active packet agree on one valid phase. Missing or conflicting markers cannot establish a stage. Listing a file in `routed_docs` grants no write or execution permission.

## Read and write boundaries

Inspector reads bounded control metadata, Markdown evidence, and Git status or
recent commit metadata from the selected repository. It does **not**:

- edit the inspected repository;
- execute project-declared validation commands;
- render active HTML or scripts from repository Markdown;
- expose a general JavaScript-to-Python or filesystem bridge;
- send telemetry;
- independently download an SDAD engine or migrate a project.

Inspector keeps up to six recent projects and your language, theme and scale in per-user preferences. Pane widths and scan mode use browser storage for the current origin and may change with the port. Saved corrections and resume baselines stay outside the project.

## Automatic product update

The frozen app checks the canonical `LiveTrack-X/sdad-inspector` releases at
startup and every six hours. It accepts only a strictly newer, published,
immutable release with the exact platform/architecture asset, GitHub's SHA-256
digest, bounded GitHub redirects and sizes, and exactly one expected executable
archive member.

After a verified download, the app starts a 10-second restart countdown when idle. Choose **Restart and update** to apply immediately or **Later** to postpone automatic restart for this session. The copied helper waits for the current process, retains
one `.previous` backup, atomically replaces the original portable executable,
and relaunches the same project. After the replacement starts successfully, the
new app acknowledges the handoff, removes the exact `.previous` rollback file,
and consumes the one-time success marker. Its completion notice can be closed
and also disappears automatically. A failed replacement restores the previous
file when possible and blocks automatic retry loops until the user retries.
This replaces Inspector together with the engine embedded in that verified
product release. It never downloads an engine independently or writes the
selected project.

The [Windows x64 upgrade check](docs/VERSIONING.md#update-and-compatibility-limits) covered both immediate and automatic restart from 3.3.1 to 3.3.2.

## Troubleshooting another computer

### `Failed to load Python DLL ... _internal\python313.dll`

That file came from an older one-folder build, or only its launcher was copied.
The current CPython 3.12 one-file release does not need an adjacent `_internal`
folder.

1. Do not mix an old launcher or `_internal` folder with the current release.
2. Download the official `v3.3.2` asset into a new folder.
3. Verify `SHA256SUMS`.
4. Extract and run the archive's only executable.

If the message still names another path, check whether a desktop or taskbar
shortcut points to an old copy.

### Windows Explorer still shows the old Python icon

The v3.3.2 EXE embeds the SDAD Inspector icon and product metadata. Explorer can
cache icons by full path, so manually replacing a different
`SDAD-Inspector.exe` at the same location may leave old artwork visible before
the first launch.

1. Run v3.3.2 once. Normal frozen Windows startup notifies the shell about the
   exact running EXE path and refreshes icon associations.
2. Select the desktop and press <kbd>F5</kbd>.
3. Open **Properties → Details** and confirm product name `SDAD Inspector` and
   product version `3.3.2`.
4. For a pre-launch comparison, extract the release into a new folder whose path
   has no previous icon-cache history.

Verified automatic replacement requests the same targeted refresh. This is a
cosmetic operation: failure never blocks startup, update success, or rollback.
Icon display is separate from executable behavior and SHA-256 verification.

### No window appears

- **Windows:** requires the operating-system WebView2 runtime. It is commonly
  present on current Windows, but managed or stripped systems may differ.
- **macOS:** the published asset is Apple Silicon arm64 and unsigned. Do not
  bypass organizational Gatekeeper policy; use source mode if required.
- **Linux:** requires a graphical desktop, EGL/GL/XCB/Qt WebEngine libraries,
  and an executable temporary filesystem. See
  [`docs/CROSS_PLATFORM.md`](docs/CROSS_PLATFORM.md).

## Run from source

For the `report` command, extract the [corrected source ZIP](https://github.com/LiveTrack-X/sdad-inspector/archive/629fb11fd04a8f7529f6c41f52dbdc47645dfa46.zip) and start in its root instead of cloning the tag below. The original tag can write the HTML file and then exit with an error while printing its JSON summary.

Use Git, Python 3.10+ and Node.js 22.x (22.13.0 or later). Use CPython 3.12 for packaging. The source includes the 3.3.2 engine.

```bash
git clone --branch v3.3.2 --depth 1 https://github.com/LiveTrack-X/sdad-inspector.git
cd sdad-inspector
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[desktop,build]"
npm --prefix web ci
npm --prefix web run build
sdad-inspector desktop
```

### macOS / Linux

Linux also needs a [desktop and display libraries](docs/CROSS_PLATFORM.md).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[desktop,build]"
if [ "$(uname -s)" = Linux ]; then
  python -m pip install "pywebview[qt]>=5.4,<7"
fi
npm --prefix web ci
npm --prefix web run build
sdad-inspector desktop
```

Pass a project path after `desktop` to select it directly. Otherwise the app restores a valid recent project or opens its chooser.

### Browser, JSON and offline HTML

Use one command at a time. Put the HTML report outside the inspected project. Review its contents before sharing.

```bash
sdad-inspector serve /path/to/your-project
sdad-inspector inspect /path/to/your-project --pretty
sdad-inspector report /path/to/your-project --output /path/outside-project/report.html --redact-paths --redact-evidence
```

The service binds only to `127.0.0.1`, creates a new session token for every
run, validates Host and Origin, and applies `no-store` to API responses.

## Architecture

```mermaid
flowchart LR
    Repo["Selected SDAD repository\nread-only bounded files"] --> Adapter["ProtocolAdapter\nofficial-sdad-3"]
    Engine["Authenticated SDAD 3.3.2\nDoctor runtime"] --> Adapter
    Adapter --> Snapshot["Inspector snapshot schema 2"]
    Snapshot --> Service["Token-authenticated\n127.0.0.1 service"]
    Service --> UI["React UI\nbrowser or pywebview"]
    Release["Immutable GitHub release\nasset digest + one member"] --> Updater["Frozen product updater"]
    Updater --> App["Inspector executable only"]
```

The package keeps engine rules in the adapter/runtime boundary, Inspector
orchestration in Python, and presentation in the shared React bundle. Product
update is separate from engine acquisition and project migration.

## Public documentation

- [`README.ko.md`](README.ko.md) — complete Korean guide
- [`README.ja.md`](README.ja.md) — Japanese guide
- [`README.zh-CN.md`](README.zh-CN.md) — Simplified Chinese guide
- [`docs/SDAD_INTEGRATION_CONTRACT.md`](docs/SDAD_INTEGRATION_CONTRACT.md) —
  engine, report, state, and adapter compatibility
- [`docs/CROSS_PLATFORM.md`](docs/CROSS_PLATFORM.md) — exact platform targets
  and evidence limits
- [`docs/RELEASING.md`](docs/RELEASING.md) — current version authority,
  same-commit candidate promotion, immutable tags, and retry boundaries
- [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) — layout, tokens,
  components, and responsive behavior
- [`docs/LOCALIZATION.md`](docs/LOCALIZATION.md) — product UI translation and
  verbatim repository-evidence boundary
- [`docs/VERSIONING.md`](docs/VERSIONING.md) — shared release numbers, distinct
  product/engine identities, and publication boundaries
- [`docs/releases/v3.3.2.md`](docs/releases/v3.3.2.md) — current published release
- [Verification receipts and comparison](docs/VERIFICATION_RECEIPTS.md) · [Correction history and recovery](docs/CORRECTION_HISTORY.md)
- [3.2.4 release notes](docs/releases/v3.2.4.md) · [All release notes](docs/releases/)

## Build and validation

An unsigned local one-file build must use official CPython 3.12 and an
authenticated engine whose version equals the Inspector product version:

```bash
npm --prefix web run build
python scripts/build_native.py
python scripts/smoke_native.py tests/fixture-projects/state-v2
```

Run these local checks from the repository root.

```bash
python scripts/release_metadata.py --check
python scripts/validate_public_repository.py
python scripts/validate_release.py
python scripts/validate_sdad_compatibility.py --runtime sdad_inspector/bundled_engine
python -m unittest discover -s tests -v
npm --prefix web run typecheck
npm --prefix web test -- --run
npm --prefix web run build
python scripts/validate_browser_contract.py
python scripts/validate_static_report.py
python scripts/validate_native_contract.py
python scripts/build_native.py --check
```

The regular cross-platform workflow builds and directly smoke-launches Windows,
macOS, and Linux candidates. A separate clean runner downloads each archive,
checks its single member, and launches it again. These short-lived CI artifacts
are not releases.

The tag workflow promotes the exact same-commit
main candidate, verifies its version and archive hashes, and repeats downloaded
portable smokes without rebuilding. It publishes the three archives,
`SHA256SUMS`, and a candidate provenance manifest with GitHub attestations only
after all gates pass. Existing tags and Releases are never replaced. See
[release maintenance](docs/RELEASING.md) for the version authority, retention and
retry rules. The [3.3.2 publication run](https://github.com/LiveTrack-X/sdad-inspector/actions/runs/52549539750)
downloaded, verified and launched all three public archives. The
[candidate manifest](https://github.com/LiveTrack-X/sdad-inspector/releases/download/v3.3.2/candidate-manifest.json)
identifies the source commit, build run and archive hashes.

## Current limitations

- No installer, code signing, notarization, package registry, or broad stable
  support guarantee.
- The automatic updater is an unsigned portable self-replacement flow, not a
  signed install/upgrade/uninstall system. One backup cannot guarantee recovery
  from every policy, filesystem, power-loss, or endpoint-security failure.
- Hosted-runner results apply to the exact artifacts and runner images, not every
  OS build, GPU, display server, security product, or physical computer.
- PyInstaller one-file startup extracts embedded dependencies into an OS
  temporary directory. Linux `noexec` temporary filesystems are outside the
  tested boundary.
- Python is embedded, but Windows WebView2 and Linux display/browser libraries
  remain operating-system prerequisites.
- Inspector is not an SDAD editor or autonomous repair agent.

## License and sponsorship

SDAD Inspector is available under the [MIT License](LICENSE). If the project is
useful to you, you can support ongoing maintenance through
[GitHub Sponsors](https://github.com/sponsors/LiveTrack-X). Sponsorship does not
change the license, support boundary, or release evidence.

When reporting a problem, include the Inspector version, OS and architecture,
SDAD version, Doctor exit code, and reproduction steps. Do not attach `.env`,
customer data, private repository content, or other secrets.
