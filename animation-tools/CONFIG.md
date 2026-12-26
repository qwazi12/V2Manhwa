# CONFIG: what is configured, and where
Matches the code at the commit it sits in; if it drifts, that is a defect.

## Project file (`projects/NAME.json`)
Field | Meaning
---|---
`name` | short plain name; also the default output folder `out/NAME/`
`about` | one line for the report
`source.origin`, `source.note` | where the material came from. A project file cannot grant release permission: only the owner's signature can
`plan` | path of the shot plan (a Python file with `SHOTS`, optional `ANCHORS`, optional `RIG`: the rig contract, format in `gates/rigcontract.py`), for projects with baked movement
`stages` | list, in order

A stage is one of:
- source files: `{"id", "files": [paths inside the tools or the project's folder], "kind": "code"|"data"|...}` (a raw kind)
- a command: `{"id", "needs": [earlier stage ids], "run": ["{py}", script, args...], "cwd": folder inside the tools, "makes": [{"id", "kind", "path", "shot"?, "frames"?}], "retries": 0-5 (default 1), "timeout": seconds (default 3600), "diagnostic": true|false}`

Placeholders in `run`: `{py}` this Python, `{root}` the tools, `{out}` the project's published files (read only), `{stage}` this attempt's folder (write here; paths in `makes` are relative to it).

Output paths: relative, inside the output folder, no two outputs of a project the same file (compared after tidying the path, ignoring capitals and how accents are stored), none inside another, none on a name the runner keeps (`manifest.json`, `manifest.json.lock`, `gate-report.md`, `gate-report.json`, `logs/`, anything starting with a dot).
Rules checked before anything runs: unique plain ids; needs only earlier stages; the command is this Python; output paths relative; kinds known to the policy; source files inside the tools or the project folder; output folder not inside the tools' code.
Projects today: `ch34-sample.json` (the 708-frame regression scene), `storm-street.json` (a second, unrelated scene). Both grey only.

## Release policy (`studio/policy.py`, the single source)
Kind | Gates and rule versions
---|---
plan | coverage cov-2, frames tl-2
bake | source src-1, joints jnt-1, movement mov-5, camera cam-3, blocking blk-2, contact int-1, timeline tl-2, continuity cut-2
sheet | sheet sheet-1
world | world world-1
preview | review review-1 (a person, role reviewer)
plate | plate: not built
sound | sound: not built
film | timeline tl-2, sequence: not wired, shot: not wired, playback owner-1 (a person, role owner)
Raw kinds (no gates): panel, code, data, report. A gate marked not built or not wired blocks whatever is on record.
Which check answers which gate: `studio/gateset.py` (ROUTES), the one place a gate is wired.

## People and roles (`studio/signer.py`, `studio/trust/`)
Setting | Value
---|---
Signature tool | `/usr/bin/ssh-keygen -Y sign|verify`, Ed25519 only
Namespace | `studio-decision-v1@v2manhwa`
owner | may: release permission for the source, playback, and anything a reviewer may
reviewer | may: resolve NEEDS REVIEW findings, record a reviewer's look. May not: override a FAIL, grant release
Tools | no key, no role; their verdicts are recomputed, never signed
Enrolled | nobody

## Environment
Variable | Used by | Meaning
---|---|---
`MANHWA_PROJECT` | `regress/m0.py` private tests, plan coverage | folder of the recap project's panels (not in this repository). Unset: those tests are skipped and reported as skipped

## Times
Timestamps in manifests and logs are UTC (`...Z`).
