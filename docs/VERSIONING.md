# Product and protocol versioning

Status: Active policy from release 3.2.4 onward

Inspector and its default bundled SDAD Protocol use the same release number
starting with Inspector 3.2.4. This identifies a release family, not a shared
repository, artifact, schema or verification result.

| Item | Current fact |
| --- | --- |
| Default engine in Inspector 3.3.1 source candidate | SDAD Protocol 3.3.1, authenticated runtime files from released tag `v3.3.1` at `0a757cf049414d52655e2b8ba3361a231cf6232f` |
| Published Inspector | [3.3.0](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.3.0) with SDAD Protocol 3.3.0 |
| Previous Inspector release | [3.2.4](https://github.com/LiveTrack-X/sdad-inspector/releases/tag/v3.2.4) with SDAD Protocol 3.2.4 |
| Historical releases | Original tags, assets, checksums, notes and results stay unchanged |
| Explicit source-mode engine selection | Authenticated releases 3.2.1–3.2.4, 3.3.0 and 3.3.1 |
| State / Doctor report / Inspector snapshot schemas | State 1–2, report 1–2, snapshot 2; no migration introduced |

The jump from Inspector 0.0.5 to 3.2.4 aligns numbering with the existing Protocol
release. It does not claim years of product maturity, signed distribution,
broader platform support, user acceptance or a new state schema. Protocol 3.2.4
was already released; this alignment did not retag or republish that repository.

## Authorities and generated text

`sdad_inspector/version.py` owns the Inspector product version. Protocol owns its
own version, source commit and release tags. Inspector records each supported
engine's commit and content digest in `sdad_inspector/engine.py`;
the [integration contract](SDAD_INTEGRATION_CONTRACT.md) documents this boundary.
Runtime observations must continue to show the engine actually selected, even
when its version differs from the Inspector product.

Inspector 3.3.1 includes the pinned Protocol runtime in
`sdad_inspector/bundled_engine`. Its manifest identifies the released tag, peeled commit and runtime layout.
The full Protocol checkout and its bundled subset have separate expected digests.
Source inspection can select older authenticated checkouts explicitly with
`--sdad-checkout`. A native build requires matching product and engine versions.

`python scripts/release_metadata.py --sync` updates Windows version resources and
the single managed source-version block in each README. It does not infer that
a release exists, rewrite download URLs or rewrite historical notes. `--check`
requires exactly one complete current block per README and matching resources.
Candidate notes must explicitly say they are unpublished until publication is
verified. Published download guides change only after the corresponding release
and asset identity are confirmed.

## Paired release procedure

1. Select one unused shared version for the intended pair. Scope and version
   changes are authorized work; commit, push, tag and publication remain separate
   actions requiring the applicable owner authorization.
2. Validate Protocol under its own rules and establish its immutable released
   commit and authenticated content. Preserve its raw results and failures.
3. Pin that exact Protocol identity in Inspector, retain supported older engine
   identities, and capture/replay the required compatibility fixtures. A matching
   string alone never authenticates an engine.
4. Build Inspector with a clean authenticated engine whose version equals its
   product version. Native preparation rejects mismatches, even when the older
   engine is supported for explicitly selected source inspection.
5. Complete Inspector's own same-commit main checks, native builds, direct and
   downloaded smokes. With release authorization, promote those exact archives
   through the tag gates described in [release maintenance](RELEASING.md).
6. Report each repository's tag, commit, workflow outcomes, artifacts and actual
   publication state separately. A pair is published only when both publications
   are confirmed. Update current download guides from those observed results.

A shared number is not a cross-repository transaction. If Protocol is published
and Inspector fails, report that partial state and retain failure evidence. Do
not move the Protocol tag, replace assets, or claim Inspector was published.
Retry only within the documented immutable-candidate recovery rules. Changed
release content that requires a new tag uses a new unused shared version;
otherwise defer the unfinished partner without inventing a completed pair.

## Update and compatibility limits

On December 11, 2026, the published Windows x64 Inspector 3.2.4 downloaded and
verified the 3.3.0 release through its in-app updater. Selecting **Restart and
update** closed 3.2.4 and automatically reopened the same project in a new
3.3.0 process at the original executable path. The installed executable matched
the SHA-256 of the executable inside the public 3.3.0 ZIP. The bundled Doctor
reported 3.3.0, and the project's files and directories were unchanged.

The updater verifies the asset for the running platform before replacement.
The new executable carries its own bundled engine. The Windows check above
covers the in-app upgrade. The release workflow also downloaded and ran the
published archives on Windows, macOS and Linux. [Public download checks](https://github.com/LiveTrack-X/sdad-inspector/actions/runs/48536827203)

Continue to distinguish product version, actual engine version, state schema,
Doctor report schema, Inspector snapshot schema, command result and user
acceptance. Matching version numbers do not authorize project writes, automatic
state promotion, release, signing or acceptance claims.
