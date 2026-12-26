# M0 — make the gates real: what was built, how it was tested, what is still open
Date: 2026-12-26. Paths are inside `animation-tools/`. Python 3.13.2, numpy 2.3.5, OpenCV 5.0.0, ffprobe 8.1.2.
No drawing was requested and no film was rendered. One 12-frame grey test clip is encoded by the test suite, and one five-view grey check of shot N was made.

## Status
Built and tested. **Not closed**: two lists below need a person's decision, and three limits are stated at the end.

## What was built
| Piece | File | What it does |
|---|---|---|
| Production manifest | `studio/manifest.py` | One record of every file: version, hash, the inputs it was made from (with their hashes), shot and frame range, each gate's verdict with evidence and rule version, waivers, releases, and whether the source material may be released at all. |
| Release guard | `studio/manifest.py guard()` and `promote()` | Release stops, writing nothing, if anything under the film is unregistered, missing, changed, built from a changed input, unchecked, checked only as an older version, FAIL, or NEEDS REVIEW that no person resolved. A FAIL cannot be waived. A waiver holds for one exact version only. |
| Draft mode | same | Diagnosis is still possible, but only when asked for by name. Every frame is marked DRAFT, the file is named so, and it is recorded as never releasable. Assembly with neither flag is refused. |
| Wired into assembly | `film/comp.py`, `film/chapter.py` | Both now call the guard before any frame is written. `chapter.py` also refuses a drawing request when a character reference is missing. |
| Check runner | `studio/check.py` | Runs every non-drawing check on the sample and writes each verdict into the manifest. `status` lists what blocks a release. |
| Timeline gate | `gates/timeline.py` | TL-01 frame counts, TL-02 timestamps, TL-03 plan gaps, TL-04 the delivered file's decoded frame count and spacing, TL-05 whole-frame shot lengths. |
| Continuity gate | `gates/continuity.py` | PRES-01 people named by a shot are in the data and nobody pops in or out; CUT-01 positions across cuts; CUT-02 cast across cuts; CUT-03 holds carry across cuts; CON-01 holds last until a declared release. Reads the baked data. |
| Coverage gate | `plan/coverage.py` | COV-01..04: every source panel is in a shot or excluded with a written reason. |
| Source check | `studio/check.py` SRC-01 | Re-bakes the scene and compares bytes, so checks that read the scene are only accepted for a bake that really came from it. |
| Plan vocabulary | `grey3d/shots34.py` header | `release=`, `enter=`, `exit=`, `jump=` let the plan state a let-go, an entrance, an exit, or a cut to another place or time. Without the statement the gate fails. |

## Tests: `python3 regress/m0.py` → 39 of 39 pass (`m0-suite-result.json`)
The untouched sample is first shown to be clean under the new gates. Each negative test plants one fault in a fresh copy and must produce a new FAIL of the named rule. Anything the baseline already shows is not counted.

| ID | Planted fault | Caught by |
|---|---|---|
| REG-10 | ten frames deleted from the movement data | TL-01, TL-02 |
| REG-10b | one frame repeated | TL-02 |
| REG-10c | a gap between two shots in the plan | TL-03 |
| REG-10d | delivered file one frame short | TL-04 |
| REG-10e | delivered file unreadable | TL-04 (fail, not pass) |
| REG-10f | a shot length that is not whole frames | TL-05 |
| REG-11 | a person 2 m somewhere else after a cut | CUT-01 |
| REG-12 | the hand that made the catch is off him in the next shot | CUT-03 |
| REG-12b | a hold let go mid-shot with no release in the plan | CON-01 |
| REG-13 | a named person missing from a shot | PRES-01 |
| REG-13b | a background person blinks out and back | PRES-01 |
| REG-13c | someone gone after a cut with no exit in the plan | CUT-02 |
| REG-14, 14r | a failed sheet under the film; real `comp.py --release` | manifest FAIL; exit 1, BLOCKED, delivered file untouched |
| REG-15, 15r | a drawing missing; real `chapter.py comp --release` | MISSING FILE / UNREGISTERED; exit 1, nothing written |
| REG-16 | drawing request with the character reference missing | request refused |
| REG-17, b, c | three narration panels dropped; exclusion with no reason; shot from a panel that does not exist | COV-01, COV-03, COV-04 |
| REG-18 | a sheet changed after approval | CHANGED |
| REG-19 | movement changed after sheets and film were made | STALE INPUT on all of them |
| REG-20 | a sheet redrawn | its old approval and the film built on it stop counting |
| REG-21 | a required check never run | NO VERDICT |
| REG-22, b, c | NEEDS REVIEW blocks until a person resolves it, for that version only; a FAIL cannot be waived; a made-up verdict is refused | manifest |
| REG-23 | source with no release permission | NOT AUTHORISED |
| REG-24, b, 24r | a draft can never be released; assembly without `--release` or `--draft` is refused | manifest; real `comp.py` |

Positive tests (allowed things must pass): POS-01 a twelve-frame hold; POS-02 a declared cut to another time; POS-03 a declared release on a cut; POS-04 everyone out of the camera's view; POS-05 a declared exit; POS-06 a clean film is released and logged; POS-07 repair (redraw, re-check, rebuild, re-check) unblocks.

The older library (`regress/run.py`) still catches 9 of 9.

## What the new gates found in the untouched sample, and what was done
| Finding | Rule | Action |
|---|---|---|
| The plan ran to 39.71 s (709 frames); the scene and the film have 708 | TL-01 | Plan end corrected to 39.7 s. |
| The storm's source vanishes mid-shot L, the wounded man appears mid-shot O, and the hero lets go of the disciple in M, none of it stated in the plan | PRES-01, CON-01 | Declared in the plan (`exit`, `enter`, `release`). These match what the scene was already written to do. |
| Shot N: the hero turned 172° on planted feet while standing up (foot slide 0.069 m a frame) | BLK-05 | The turn now happens while he is still down on his elbows; he then rises on feet that stay put. N passes. Joint, movement, camera, contact and both regression suites re-run and pass. **This is a grey movement fix judged by me from the five-view check, not an approved performance.** |
| Whole-chapter plan: 59 of 74 new shot lengths are not whole frames (this is why the rough cut is 3,820 frames against 3,826) | TL-05 | Not changed. The plan is blocked until lengths are whole frames. |
| Whole-chapter plan: 11 story panels not accounted for | COV-01, COV-02 | Nine panels with no story content were excluded with reasons. The 11 are listed below for a decision. |

## Real state after M0 (`python3 studio/check.py status`)
- Movement data: source, joints, movement, camera, contact, timeline, continuity PASS. Blocking NEEDS REVIEW.
- All 37 sample sheets: STALE INPUT, because the movement under them changed (the N fix). Six also FAIL their own sheet gate.
- Source: not authorised for release.
- Release: BLOCKED. `film/comp.py --release` exits 1 and leaves the delivered file untouched.

## Open list 1 — review flags that need a person (blocking gate)
A NEEDS REVIEW blocks release until it is fixed or a person records a decision with a reason (`studio/check.py waive bake blocking "who" "reason"`). One decision covers the current version only.
| Shot | What is flagged | Why it was not auto-failed |
|---|---|---|
| D | everyone stops and changes speed faster than a runner can; feet slide up to 0.115 m a frame | the storm is dragging them (outside force declared) |
| L | speed changes up to 6.5 m/s in a frame; moves up to 0.47 m in a frame | the blast throws them (outside force declared) |
| M | speed change of 1.2 to 1.5 m/s in one frame as they land | at the limit; outside force declared |
| U | hero: speed change 1.2 m/s in a frame, planted foot moves 0.049 m | start of his sprint; under the 0.06 m review limit |
| V | wounded man's feet move 0.070 m a frame; hero's braking foot 0.058 m; speed change 1.6 m/s | he is falling and being caught; the hero is braking |

## Open list 2 — story panels with no shot and no exclusion (coverage gate)
| Panel | What it shows (from the panel records) |
|---|---|
| 004_001 | the grey-haired man lunging forward, shouting for everyone to fall back |
| 004_005, 004_006 | the violent red-streaked moment: bodies thrown, a man screaming |
| 008_003 | a huge close-up of a stern bearded face over a crimson scene, small dark figure at right |
| 012_008 | a call for everyone to attack together, two teal-robed cultivators in motion |
| 006_008, 008_002, 008_008, 012_003, 012_006, 019_003 | text only: dialogue or thought balloons and one caption |
Each needs one of: a shot, a place in a neighbouring shot's sound, or an exclusion with a reason.

## Limits, stated plainly
1. The movement and camera checks still read the scene, not the baked file. They are only accepted because SRC-01 proves the bake is byte-for-byte what the scene produces. Reading the bake directly is still the better fix (M1).
2. The manifest is wired into the two assembly tools and the check runner. It is not yet wired into guide rendering, drawing, plates, sound or the story sheet, and the AI sequence and shot verdicts are not yet imported for a film. With no orchestrator (M1), stages are still started by hand.
3. Holds in the delivered picture are not yet accounted for frame by frame. That needs the exposure sheet (M2). TL-04 checks count and spacing only.
4. Nine plus thirty-nine tests show these named faults are caught. They do not certify the physics in general: one human rig, and contact rules tested on one catch.

## Exact commands
```
python3 studio/check.py bake        # re-check the movement data and record verdicts
python3 studio/check.py sheets      # register the sample sheets with the verdict on file for that exact file
python3 studio/check.py status      # what blocks a release
python3 regress/m0.py               # 39 tests (set MANHWA_PROJECT for the two chapter-tool tests)
python3 regress/run.py              # the older nine
python3 gates/timeline.py ; python3 gates/continuity.py ; python3 plan/coverage.py
python3 gates/run_all.py            # one report, now 19 rows
```
