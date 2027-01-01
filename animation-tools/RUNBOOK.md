# RUNBOOK: the studio runner
How to run, stop, resume, re-run, read the logs, read a failure, and release. Matches the code at the commit it sits in; if it drifts, that is a defect.

## Run a project
    python3 studio/run.py projects/NAME.json [--out DIR]
Everything a project makes goes into its output folder (default `out/NAME/`, not in git): the files, `manifest.json`, `gate-report.md`, `gate-report.json`, `logs/`.

Where the files really are: every successful stage becomes one read-only folder, `OUT/.store/STAGE/VERSION/`, and `manifest.json` names the version in force for each file. `OUT/NAME` is a link to that version, kept for people and for `{out}` in commands. The manifest is the truth; the links are checked before every stage and repaired by every run. Nothing that was published is ever written over: a new result is a new version, the record switches to it in one write, and the old version is removed by a later run once no record names it.

Exit code | Meaning
---|---
0 | every stage completed and nothing blocks a release
3 | every stage completed, a release is blocked (the report says by what)
1 | a stage failed or was blocked by its inputs
2 | the project file is not valid; nothing was run or written

## Prepare and continue a source project (metadata only)
    python3 studio/studio_app.py prepare --entry-spec INPUT.json --entry-sha256 HASH
    python3 studio/studio_app.py continue-scene --project BASE.json --project-sha256 HASH --request CURRENT_METADATA.json --request-sha256 HASH --output NEXT.json
The continuation requests current scene-local work through the actual department graph, including motion, camera, world, actors, sound, physical work and each scene's numerical finishing preparation. It requires exact current metadata pins and source identity, creates a fresh same-folder project, and never starts a private worker or claims production authority. It is not a release or a finished studio: actual signed source, approved rig/art, independent physical, picture and sound checks, and the remaining ordinary production stages still have to pass.

## During the code-only build: test without generating media
    python3 regress/ci_source.py --list
    python3 regress/ci_source.py --only REVIEWED_SUITE
Use the conservative source-suite runner with explicit reviewed suite names. It checks source and named tools before launch, uses blocking media-tool stubs, and records deferred/blocked suites as not passed. It is not a sandbox for arbitrary absolute tool paths; independently read each current test before running it directly. Do not run the unrestricted registry sweep, `regress/m1.py`, `regress/f4_evidence.py`, or any fixture that creates a still, image, audio or video until the owner explicitly authorizes the media-test phase. An attempted but stopped media-capable test is not a test result. Actual owner approval and independent validation remain separate.

## Stop, pause, resume
Stop the runner at any time (Ctrl-C or kill). Nothing half-made is published: each attempt writes into its own folder under `OUT/.staging/` and files appear in `OUT/` only when the whole stage succeeded. Run the same command again to resume: finished stages are kept (CURRENT), unfinished ones run. Staging folders left by a killed runner are removed by the next run.

If a run dies or fails while publishing: the record still names a complete, intact version of every file (the earlier one, or the new one for all of a stage's files together, never a mix). Run the same command again. It clears what the dead run left in `.staging/` and `.store/`, puts the links right and carries on. A stage that could not publish is a FAILED row in the report with the reason.

## Re-run
Run the same command. A stage runs again only if something it depends on changed: its command, an input file, a script it runs or imports, the Python version, or the policy. To force an independent rebuild, choose a fresh output folder rather than deleting evidence. Gates are run again on every run whatever is on record.

## Logs
- `OUT/logs/run.jsonl`: one JSON line per event with `timestamp` (UTC), `level`, `service`, `runId`, `project`, `stage`, `state`.
- `OUT/logs/STAGE.log`: what each stage's command printed, every attempt.
- `OUT/gate-report.md`: stages, every gate verdict, and what blocks a release.

## Reading a failure
State | What happened | What to do
---|---|---
FAILED | the command failed every allowed attempt, or wrote no output, or an input changed while it ran | read `logs/STAGE.log`; fix; run again
BLOCKED | an input is failed, unchecked, stale or a draft | fix the stage it names first
RAN (DRAFT) | a diagnostic preview: made so you can look, never releasable | nothing; it is for looking
Problem codes in the report: UNREGISTERED, MISSING FILE, CHANGED, RECORD CHANGED, STALE INPUT, CYCLE, UNKNOWN KIND, NO REQUIREMENTS, NO VERDICT, STALE VERDICT, NO EVIDENCE, FAIL, NEEDS REVIEW, DRAFT, NOT AUTHORISED, UNSIGNED, BAD SIGNATURE, NOT BUILT, UNVERIFIED, RECORD DIFFERS.

## Release
    python3 studio/run.py projects/NAME.json --release FILE_ID DEST
This explicit runner command is the only release entrypoint; `studio_app.py` never releases automatically or with a data-only invocation. The run must end clear in that same run (gates run again, owner's signatures verified). Otherwise nothing is copied. Undo: delete DEST; the release is listed under `releases` in the manifest.

What can be released is only a file a stage of the project made or confirmed in that same run. The release step never reads a machine verdict from the record: it accepts only the checks that run performed itself, on exactly that version (problem codes UNVERIFIED, RECORD DIFFERS). A tool that calls `manifest.guard(..., 'release')` or `manifest.promote` the old way, as `film/comp.py` and `film/chapter.py` do, releases nothing.
Nothing can be released today: production authorization and current independent source, artwork, picture and sound evidence are absent. Finished-picture continuity and independent audiovisual approval are explicitly not built and the release guard refuses. Keep release separate from studio development and code/data-only checks.

## Model sheets
Give a project its model sheet data as a file stage of kind `design`, make the contract with `gates/rigcontract.py extract` in a stage that needs it, and let the bake stage need that stage. The owner approves a sheet by signing its `design` gate; nobody is enrolled, so no real sheet can be approved today. For grey development mark the sheet `"fixture": true` and the stages that use it `"diagnostic": true`: they run, everything they make is a draft, nothing of it can be released. Change a sheet and its signature no longer covers it; the contract and everything made from it show as stale.

## People's decisions (signatures)
A person's decision counts only when signed with their own Ed25519 key and their role allows it.
- Resolve a review finding (reviewer or owner): Historical Chapter 34 diagnostic only: `python3 studio/check.py --legacy-chapter34 resolve FILE_ID GATE FINDING_ID KEY_FILE NAME "why" "what was looked at"`
- Registry: `studio/trust/allowed_signers`, `roles.json`, `revoked`. It enrols nobody. Enrolling the owner is the owner's own act: they make their own key, keep the private half to themself, and add the public line and role in a commit they approve. Never put a private key, or a test key, in the repository, a manifest, a log, Drive or a prompt.
- Revoke: add the public key to `studio/trust/revoked`. Every decision signed with it stops counting at once.
- If `/usr/bin/ssh-keygen` is missing, nothing verifies and nothing can be released or signed.

## Historical Chapter 34 files
The chapter-specific checker, scene/shot tables and legacy film scripts remain in place solely to preserve older regression fixtures and diagnostic reference. Production project commands and declared source ancestry referencing them are refused; use the generic `studio/run.py` and native planner/workers. A standalone historical command requires an explicit legacy flag. No production pipeline depends on a fixed Chapter 34 story.

## Tests
    python3 regress/m1.py        # runner, movement, camera, transactions, signatures, release
    python3 regress/m2.py        # movement repairs (56 tests): bends and joint speed (MOV-10 to 12, calibrated per motion), getting up without sliding feet, entrances that form (PRES-03), the limb solve (bones keep their length, knees and elbows stay off the ground), paths (no instant change of speed), feet (a planted foot stays on its mark), and the five shots that failed blocking
    python3 regress/m0.py        # approvals and gates (set MANHWA_PROJECT for the five private tests; a skip is not a pass)
    python3 regress/m3_design.py # design sets (91 tests), rules dsn-1: picture files and hashes, source panels, complete views, views measured from the pixels, sheet lengths that follow from the pictures, approval void when anything changes. Made-up mannequins only
    python3 regress/m4_finish.py # exposure sheets and layer stacks (96 tests), rules exp-5 and lay-3: cadence per kind of movement, real drawing changes, files, origin; layer order, holes, repeatable compositing, frame export and stale export
    python3 regress/m6_world.py  # world actors (27 tests), rules wld-1 and ASM-10: waiting passes, frozen fails, the camera is never acting, off-screen jumps, missing and copied actors, unconscious bodies; and the real sample before the 26 Dec repair (must fail, actor by actor) and after
    python3 regress/m10_worker.py # the drawing worker (21 tests), rules work-2: jobs to pose sheets, key sheet first and its cel as the anchor of the rest, the drawer's pictures kept so a rule change draws nothing, per-actor invalidation, refused inputs, empty, shifted, shrunk and frozen drawings, a second try, keying, colour evened between sheets; no Codex and no Blender needed
    python3 regress/m9_art.py    # each actor in the drawings (30 public tests and 1 private), rules art-2 (the plan's ledger of who is drawn when; bounded uncertainty; Dot's three bypasses N11 to N13). The private test reads real measurements: set MANHWA_PRIVATE_FIXTURES, a skip is not a pass. Art-1 was: Dot's eight controls (moves, frozen, responds, camera only, justified hold, occluded, ambiguous, wrong direction), forged and copied landmarks, missing actor, false occlusion, broken records, a freeze in the middle, and the real shot W pair of 26 Dec, which must fail
    python3 regress/m8_composition.py # source composition (17 public tests and 4 private that read the real panel records: set MANHWA_PRIVATE_FIXTURES, a skip is not a pass), rules cmp-2 (a subject missing from frames, or without feet, fails and is never dropped in silence): size against the panel and not against the plan, facing, view, place, a full figure cut by the frame, records that do not say, no record; and the real shots H, Q and T as they were (fail) and are (pass)
    python3 regress/m7_air.py    # one air (23 tests), rules air-3 (a thing with drag 0 is not carried; falling is not moving in calm; mass and drag used; a rigid thing held in every direction; short, missing or not-a-number tracks fail, never crash): one gust on hair, a sash, a branch with a leaf, dust and a set stone; shelter behind a wall; still air; each fault put in by hand (frozen, against the wind, swaying in calm, early, left blown, torn root, dust restarted as at a cut, unknown material); a camera truck past two depths; and the sample scene: its hair's own wind against the world field (179 degrees apart at frame 619 while the HAIR_AIR switch is off) and that the switch moves hair only
    python3 regress/m5_assemble.py # guide pack and assembly (31 tests: also a hair guide with missing, fewer or more points refused, a pack with no verified copy of its movement refused, a rolled guide camera, paint under every foot, contact groups, per-layer lineage, loose-thing layers, two background planes, every-frame sheets) on a made-up scene: needs ffmpeg, no Blender. Stale pack, changed movement (and a shot it did not touch), missing drawing, borrowed design, unknown folder, a failed shot not exported, video out of order,
# the painted background laid on the set (marks land where the camera sees them, a flat crop refused, missing paint measured, a pack for another set refused)
    python3 regress/run.py       # past mistakes on the sample: each of the ten must still be caught (bakes the current scene itself; a saved bake.json is never picked up; prints which sources and data it judged)
