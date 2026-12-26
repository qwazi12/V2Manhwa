# Quality gates, enforcement, diagnostic run, regression matrix

## Gate coverage
"Executes" means it ran today. "Enforced" means a later stage refuses to run without its PASS.

| Check asked for | Tool | Measurable rule | PASS / FAIL / NEEDS REVIEW with rule, frames, expected, observed | Executes | Enforced |
|---|---|---|---|---|---|
| Anatomy (rig) | `grey3d/joint_check.py` | every joint angle against a range-of-motion table | yes | yes, PASS | no |
| Anatomy (drawings) | `film/sheet_gate.py`, `gate/image_gate.py`, `chapter.py judge` | AI describes, code scores severity × confidence | verdict and defect list; no frame range for sheets | yes (earlier / last night) | only in `shot-test-01` via `gate/lock.py` |
| Physiology (expression, breathing) | none | | | | |
| Character identity | AI judge inside sheet and sequence gates | none numeric | defect text only | yes | no |
| Biomechanics, joint limits | `joint_check.py`, `check3d.py`, `blocking.py` BLK-01 (braking distance v²/2a, a ≤ 7 m/s²), BLK-02 (speed change ≤ 1.2 m/s per frame) | yes | yes | yes | no |
| Ground contact | `check3d.py` foot lock, `blocking.py` BLK-05 (planted foot < 0.03 m per frame), BLK-06 balance | yes | yes | yes: N FAIL 0.069 m | no |
| Object interaction (props) | none | | | | |
| Action and reaction | `gates/interaction_check.py` INT-01..05 | slow before touch, hand within 0.14 m, held body moves ≥ 0.04 m, supporter dips ≥ 0.012 m, no pass at ≥ 1.6 m/s | yes | yes, PASS on shot V | no |
| Physics (environment) | `world/qa.py`, `world/test_world.py` | cause before effect, gravity, wind consistency | yes | yes, ALL PASS | `world/deliver.py` refuses a failing world; the film path does not |
| World continuity (pictures) | AI judge in `sequence_gate.py` | none numeric | defect text | earlier | no |
| Camera continuity, composition | `grey3d/camera_gate.py` | subject in frame, 180° line, headroom, progression every 2–4 s | yes | yes, PASS | no |
| Temporal consistency | `sequence_gate.py` (picture change between drawings: same < 0.35, jump > max(4 × median, 9)); frozen-frame check in `grey3d/film.py` | partly numeric | yes | earlier: 6 PASS, 16 FAIL | no |
| Source fidelity | `film/shot_gate.py` (shot against its panel), `check_story.py` | AI | verdict | earlier | no |
| Narrative completeness | none | | | | |
| Frame count and timing | none | | | | |
| Effects | none numeric | | | | |

## Do the gates enforce anything?
No, with two small exceptions.
- `gate/lock.py` works exactly as intended: it accepted an approved file and refused the same file after one byte changed (tested today). It is called only by `shot-test-01/assemble.py`.
- `world/deliver.py` refuses a world that fails `qa.py`.
- `film/comp.py` and `film/chapter.py` contain no reference to any verdict, hash or lock (checked by search). `gates/run_all.py` exits 1 and prints BLOCKED, and nothing consumes that exit code.
- A repair replaces a sheet and its own verdict, but nothing marks the composite, the sequence verdict or the story sheet built from the old sheet as stale.

## Diagnostic run (today, `diagnose.py`, results in `diagnostic.json`)
### Normal operation
| Worker | Result | Time |
|---|---|---|
| Plan gate self-test | PASS (3 planted faults caught) | 0.0 s |
| World engine self-test | ALL PASS | 2.4 s |
| World gate, courtyard | WORLD HOLDS TOGETHER | 1.1 s |
| Bake | 708 frames; identical bytes on a second run | 3.9 s |
| Joint check | PASS | 0.4 s |
| Movement check | PASS: no faults | 0.8 s |
| Camera gate | PASS, one written exception | 0.9 s |
| Blocking, all shots | exit 1: shot N FAIL (hero foot slide 0.069 m); 5 NEEDS REVIEW | 2.9 s |
| Contact events | INT-01..05 PASS | 0.1 s |
| Regression library | 9 of 9 caught, current scene clean | 3.1 s |
| All gates report | BLOCKED | 8.1 s |
Not run today on purpose: drawing, plates, Blender guides, compositing, sound, AI judges (they draw, render or spend).

### Planted faults
| Fault | How planted | Caught? | By | Why |
|---|---|---|---|---|
| Incorrect frame count | 10 frames deleted from the bake | **MISSED** | | no tool compares frame count with shot length × 24 |
| Inconsistent positions across a cut | hero moved 2 m for the whole of the last shot | **MISSED** | | checks look inside one shot; nothing compares the end of a shot with the start of the next |
| Broken contact | supporting hand lifted 0.6 m through the last shot | **MISSED** | | a contact is tracked only in the shot that declares it; the hold is not carried forward |
| Missing character | wounded man removed from one shot | **MISSED** by tools that read the bake | | the "who is in frame" check reads the scene module, not the bake, so it cannot see a damaged bake |
| Stale approval (lock) | approved file changed by one byte | caught | `gate/lock.py` | hash compared |
| Stale approval (film) | by search of the assembly code | **not enforced** | | assembly reads no verdict |
| Missing drawing, new route | sheet folder emptied (in a temporary copy) | **not blocked** | | `chapter.py` writes a grey "not drawn" card and exits 0 |
| Missing character reference, new route | reference path pointed at a missing file | **silent** | | the reference is dropped and the drawing request still goes out |
| Missing drawing, sample route | not executed (would start a render) | by reading: stops with an unnamed AttributeError | | no named check |
| Frame count of delivered files | counted with ffprobe | sample 708 = plan 708; rough cut 3,820 ≠ plan 3,826 | | per-shot rounding; nothing compares them |

Result: of four faults planted in movement data, none was caught. The checkers are good at the nine mistakes they were written for and blind next to them.

## Regression matrix (`regress/run.py`, all executed today)
| ID | Past mistake | Caught by |
|---|---|---|
| REG-01 | rescuer runs past the wounded man | INT rules |
| REG-02 | no weight transfer at the catch | INT-03 |
| REG-03 | hand comes off after touching (inside the contact shot) | INT-02 |
| REG-04 | teleport inside a shot | BLK-04 |
| REG-05 | instant stop | BLK-01, BLK-02 |
| REG-06 | two bodies in the same space | BLK-03 |
| REG-07 | body with no support | BLK-04, INT-02, INT-04, INT-05 |
| REG-08 | knees folded through the body | joint check on a saved plan |
| REG-09 | elbow bent backwards | joint check on a saved plan |
To add from today: REG-10 frame count, REG-11 position jump across a cut, REG-12 contact dropped in the following shot, REG-13 character missing from a baked shot, REG-14 failed sheet assembled, REG-15 missing drawing assembled, REG-16 reference silently dropped. All seven currently fail.
