# M0 — make the gates real: what was built, how it was tested, what is still open
Revised 2026-12-26 after the owner's and Dot's two reviews of M0. **Engineering M0 is closed** on the owner's instruction (see the end). Paths are inside `animation-tools/`.
Python 3.13.2, numpy 2.3.5, OpenCV 5.0.0, ffprobe 8.1.2. No drawing was requested, no film was rendered, nothing was released, and no
release permission was recorded. The only pictures made are grey five-view diagnostics of one shot and a 12-frame grey test clip.

## Two separate questions
| Question | Answer |
|---|---|
| Does the mechanism work? Can failed, stale, missing or unapproved work reach a release? | Tested by `regress/m0.py`: **91 of 91 public tests pass**, and a clean made-up studio under the real policy **does** release. Limits are listed at the end. |
| Is the chapter 34 sample ready? | **No. It is blocked**, and stays blocked: 28 failed movement findings in five shots, all old drawings marked draft, three film reviews never recorded, no release permission. |

## What the review found wrong in the first M0, and what was done
| Finding | Fix | Test |
|---|---|---|
| An approval was matched by file hash only, so it could be reused after an input changed and the same bytes were registered again | Every version has a fingerprint: kind, bytes, every input's fingerprint, shot, frame range, draft flag. A verdict counts only for the same version number **and** fingerprint | REG-25 |
| A file changed and changed back would pick up its first approval | Version numbers only go up; an approval of version 1 never counts for version 3 | REG-26 |
| A verdict stayed valid after a gate's rules changed | The policy names the rule version each gate must have been judged under | REG-27 |
| One waiver covered a whole gate, so one decision could cover five unrelated flags and any later ones | Waivers are gone. Each non-pass line is a **finding** with its own id. A person resolves one finding at a time, for one exact version, naming who, why and the evidence looked at | REG-22, REG-28, REG-29, REG-34 |
| A kind of file the policy did not list had no gates, so it passed | Unknown kind: blocked. A kind with no gates: blocked unless declared a raw input. A gate with no rule version: blocked | REG-30, 30b, 30c, POS-08, REG-36 |
| Kind, shot or frame range could be changed without losing approval | A registered id cannot change kind. Changing shot or frames makes a new version. A manifest entry edited by hand no longer matches its fingerprint | REG-31, 31b, 31c |
| Input loops were silently ignored | Refused at registration; found and reported if written in by hand | REG-32, 32b |
| A PASS could be recorded with no evidence | Refused: a PASS needs evidence and every line of it must pass. A PASS over a failing line is refused. A hand-edited empty PASS blocks | REG-33, 33b |
| The film needed only two checks, and the AI movement and shot reviews were not part of the requirement | A film now needs timeline, movement review, shot review and the owner's playback. The last three are not wired to the film's inputs yet, so they **block on purpose** until M1/M2. Background plates and sound also block until a check exists | REG-21, REG-35, 35b |
| 35 of 37 from a clean copy was reported next to a green count | Results are in three states and two groups (below). A skip is never a pass | suite output |
| The old nine-case library counted failures the unbroken scene already had | It now subtracts the unbroken scene's failures first and counts only new ones | `regress/run.py` |
| "Outside force" in the plan turned every physics failure in that shot into a review flag | A word exempts nothing. Forces, skids and hovering are authored with direction, size, time and who; the movement must agree with them (below) | PHY-01 to PHY-16 |
| An entrance, exit or release was accepted because the plan declared it | In the camera's view it needs an authored visible cause with its source panel, and is then a finding for a person. A release must be seen: the hand comes away, it does not jump | REG-13d, 13e, POS-09, REG-12c |
| Story panels could be dropped by listing them as excluded | Three ways only: a shot is staged from it, a shot carries its line or action (with shot, kind, line, reason, kept in story order), or it holds no story | REG-17 to 17f, POS-10 |
| Each shot's length rounded on its own drifts | Lengths are placed on whole frames by cumulative rounding; the check fails any drift | REG-10g |
| **Second review, reproduced on 45dbf21:** an input changed and changed back kept its old fingerprint, so a film made from it was never stale | An input's version number is now part of what a file was made from, and is compared. Direct and two-steps-up cases tested, with a control | REG-37, 37b, 37c, POS-12 |
| **Second review, reproduced on 45dbf21:** an open review under the required rules was hidden by a later PASS recorded under other rules | Findings and decisions are read from the verdict under the rule version the policy requires; nothing recorded under other rules clears or hides them | REG-38, 38b, 38c, POS-11 |
| Found while fixing the above: a NEEDS REVIEW with no finding line had nothing to decide and so did not block | Refused when recorded; blocks if written in by hand | REG-39, 39b |

## Test results
```
python3 regress/m0.py audit/M0/m0-suite-result.json
PUBLIC  (needs only this repository): 91 of 91 passed
PRIVATE (needs the drawn sheets and chapter panels): 5 passed, 0 failed, 0 skipped     <- on the working machine
```
From a clean copy of the repository the five private tests are reported as **SKIP** (not run, not a pass); `--require-private` makes a skip fail the run.

| Group | Tests | What they prove |
|---|---|---|
| Movement data | REG-10, 10b, 10c, 11, 12, 12b, 12c, 13, 13b, 13c, 13d, 13e; POS-01 to 05, POS-09 | missing or repeated frames, plan gaps, jumps across cuts, dropped holds, missing people, unseen entrances, jumping releases are caught; holds, declared cuts, declared let-go, out of view, declared exits pass |
| Physics | PHY-00 to PHY-16 | on made-up bodies: unauthored speed change fails; authored and consistent is a finding for a person; wrong direction, too small, wrong person, wrong time fail; skids likewise; floating fails unless the source shows it |
| Delivered file and timing | REG-10d, 10e, 10f, 10g | short file, unreadable file, part-frame length, rounding drift |
| Story coverage | REG-17, 17b to 17f; POS-10 | dropped panels, empty reasons, panels that do not exist, bad or out-of-order carried panels, shots too short for their words |
| Manifest under the real policy | REG-14, 15, 18 to 39; POS-06, 06b, 07, 08, 11, 12 | everything in the table above, plus: clean studio releases, repair unblocks, drafts never release, no permission blocks |
| Real tools (private) | REAL-01 to 05 | the real sample is blocked; `comp.py --release` exits 1 and leaves the delivered film untouched; no-mode assembly is refused; `chapter.py comp --release` writes nothing; a drawing request with a missing reference is refused |

Each negative test on movement data first shows the untouched baseline has no failure of that rule, then plants one fault in a fresh copy.
Each manifest test builds its own small studio, which is first proved releasable (POS-06), then breaks one thing.
REAL-04 failed on its first run: `chapter.py` called the policy without importing it. The suite caught it; it is fixed.

The older library, `python3 regress/run.py`: all nine past mistakes still produce **new** failures. It now exits 1, correctly, because the
unbroken catch shot (V) itself fails the stricter foot and speed rules.

## The real sample: `python3 studio/check.py status` → RELEASE: BLOCKED
| What | State |
|---|---|
| Source | no release permission on record |
| Movement data | source, joints, movement, camera, contact, timeline PASS. **Blocking FAIL**. Continuity NEEDS REVIEW (1 finding) |
| 37 old drawing sheets, old film | DRAFT: made before the manifest, over movement that has since changed. Kept as rough reference, never releasable. Six sheets also FAIL the sheet gate |
| Film | movement review, shot review, owner playback: never recorded |
| Whole-chapter plan | coverage NEEDS REVIEW (5 findings), whole-frame timing PASS |

### Per-shot movement findings still open (none resolved, none waived)
| Shot | FAIL (must be fixed in the grey scene) | For a person after it is fixed |
|---|---|---|
| D storm drag | 6 bodies lose 1.8 to 3.4 m/s in one frame: more than the authored pull (12 m/s²) can give, so the catch must be re-timed over more frames. 6 bodies' feet slide 0.04 to 0.115 m a frame with no authored skid | 5 stops shorter than an unaided stop, inside the authored pull |
| L blast | 6 bodies stop from 4.5 to 6.5 m/s in one frame at the end of the shot with nothing acting on them: there is no landing, slide or roll | 6 bodies at 8 to 11 m/s, speed continuous, under the authored blast |
| M landing | 5 bodies stop from 1.2 to 1.5 m/s in one frame | |
| U sprint start | the hero's planted foot drifts 0.049 m; speed change at the limit. Needs a real push-off | |
| V catch | the wounded man slides 0.7 m with both feet on the ground (frames 635 to 646) and gains 1.6 m/s in one frame; the hero's feet slide 0.058 m a frame sideways to his travel, so it is not a braking skid | |
| O | | the wounded man appears in the camera's view; authored cause: he forms out of the thinning haze (panel 006_006). Has to be seen to read |
| N | passes the gates after the turn fix | performance not approved: five-view grey preview at speed supplied for review |

I authored the storm's pull, the blast and the storm stand-in's hover in the plan because the scene clearly intends them. I authored **no** skids:
the one I tried (the hero's braking in V) the gate rejected as sideways to his travel, so it was removed. These five shots are repaired in the
grey scene at M2 (movement acceptance), N, V and W first.

### Whole-chapter plan
- **Coverage.** 93 panels: 74 staged by shots, 10 carried by a shot, 9 excluded as holding no story. One shot added: `1Jb`, the hero's lunge and
  "Everyone, fall back!" (panel 004_001), because that action and line were otherwise missing. The two violent panels are carried by `1M` as
  silhouettes and a scream. The six text-only panels are each carried as dialogue, thought or caption by a named shot, in story order.
  All ten are proposals: the plan is not approved.
- **Five findings for a person**: shots 2S, 2W, 3F, 4B and 4D are too short for the words they now carry (for example 2S: 22 words in 1.79 s).
  They are lengthened or the lines split when the dialogue is timed.
- **Timing.** 97 shots, 3,862 frames, 160.92 s. Every length is whole frames by cumulative rounding; the sample keeps its own 708 frames; total drift 0.4 of a frame.
- **Delivered files.** The old sample film decodes to 708 evenly spaced frames. The old rough cut is 3,820 frames and matches no current plan; it stays a rough reference.

## Limits, stated plainly
1. The movement and camera checks still read the scene, not the baked file. They are accepted only because the source check re-bakes and compares bytes. (M1)
2. The manifest is wired into the two assembly tools and the check runner only. Guides, drawing, plates, sound and the story sheet do not register what they make, and there is no orchestrator. (M1)
3. A decision records the name it is given. Nothing proves who typed it.
4. Holds in the delivered picture are not accounted frame by frame; that needs exposure sheets. The file check covers count and spacing only. (M2)
5. The physics rules are tested on made-up bodies and one human rig. Passing them shows these named faults are caught; it does not certify the physics in general.
6. The room-for-words rule uses three words a second. There is no dialogue or sound plan yet. (M4)

## The two reproduced cases, old code against fixed code
```
OLD code (45dbf21):
A. input changed and changed back, film not rebuilt: clean before = True | problems after = NONE (approval survived)
B. open review under r1, then a PASS under r2: blocked before = ['NEEDS REVIEW'] | problems after = NONE (review hidden)
FIXED code:
A. ... problems after = ['STALE INPUT']
B. ... problems after = ['NEEDS REVIEW']
```

## Closing M0
The owner's instruction, 26 December: once the two engineering tests pass, close M0 and go to M1; keep the five failed movement shots for M2.
Both pass, with every earlier test. **Engineering M0 is closed.** This closes the acceptance mechanism only. It approves no shot, no drawing and no release.
Still blocking, unchanged: the failed movement in D, L, M, U, V; the review finding on O; shot N's performance (the sampled-frame review asks, at M2,
for support state and centre-of-mass path, hands and elbows in contact or deliberately released during the pivot, and a continuous kneel-to-stand
weight transfer); the old drawings and film as DRAFT; the film reviews never recorded; no release permission.

Carried into M1 from the review: a signer identity and authority boundary (not text the caller supplies); one runner; every stage registering its
inputs and outputs; movement and camera checks reading the baked data directly; required-gate routing; exclusive, transaction-safe manifest writes.

Carried into the dialogue plan: 22 words do not fit 1.79 s. Each of the five flagged lines gets a speaker, start and end, source panel and measured
recording length; meaning is split across neighbouring shots or the scene is lengthened, never rushed or cut to fit. The 708-frame sample is kept
as a regression fixture, not as a fixed running time. Shot 1Jb stays at 36 frames provisionally, to be proved in a timed animatic.

## Exact commands
```
python3 studio/check.py bake        # re-check the movement data, record every verdict
python3 studio/check.py sheets      # register the old sheets and film as DRAFT reference
python3 studio/check.py plan        # whole-chapter plan: coverage and whole-frame timing (needs MANHWA_PROJECT)
python3 studio/check.py status      # what blocks a release
python3 studio/check.py findings bake blocking
python3 studio/check.py resolve ARTIFACT GATE FINDING "who" "why" "evidence looked at"
python3 regress/m0.py OUT.json [--require-private]
python3 regress/run.py
python3 gates/blocking.py N         # five-view grey diagnostic of one shot
python3 gates/run_all.py            # one report, 19 rows
```
