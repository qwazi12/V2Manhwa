# Foundation repair: roadmap and shared contract

Branch `foundation-repair`, from main `60dae44`. This amends the audit's ROADMAP.md with the owner's instructions of 2026-12-31. No production render, paid call or release until F1 to F4 are independently validated.

## Milestones

A milestone closes only when its tests pass **through `studio/run.py`** and Dot or Astra has reviewed it. Status is kept here.

| # | Milestone | Done when | Status |
|---|---|---|---|
| F1 | **Complete gate coverage.** One registry of every rule; obligations generated from the project itself: every entity, relationship and time interval | an entity, rule or interval with no evidence blocks; every rule family has a valid control and a planted fault; nothing is skipped silently | in progress |
| F2 | **Character construction.** Four-view model sheet, anatomical rig with separate left and right sockets, hands, feet; assembled-character and articulation gate | detached boot, reversed thumb, extra or missing limb, swapped sides, open neck seam each block; a sound skeleton with bad assembly blocks | in progress |
| F3 | **Corrected checkers.** Time-based angular limits on every sample; finite support surfaces; signed surface contact; per-part picture evidence; sound cues | Dot's points A to E are tests; no value is checked against itself | in progress |
| F4 | **Lineage and approvals.** Every output bound to the exact inputs; stale approvals void; only approved designs | a changed sample, swapped asset or stale approval blocks everything after it | in progress |
| F5 | **Story to plan.** A chapter or typed story gives beats, state, shots, cameras, acting, contacts, connecting moments | The Last Step text and an unrelated story each give a complete plan; no scene name, time or position in the engine | in progress |
| F6 | **Plan to movement.** Actions (run, slip, brace, reach, grip, pull, release, recover) solved on the F2 rig in the world | both stories bake with the same code and pass F1 to F3, or fail with a named cause | waits for F2, F5 |
| F7 | **Repair loop.** A failure names rule, entity, frames, artifact, cause and department; only that is redone | a planted fault is routed, repaired, rechecked; attempts limited; then sent for review | in progress |
| F8 | **Rendering department.** Bloodshot reads approved layers only | it refuses unapproved input and cannot move a body part | waits for F1 to F4 |

24 fps is the baseline. 48 and 60 are export options sampled from the same movement.

## Work already elsewhere

Dot's local branch `dot/takeover-local-20261227` holds a declarative scene chain, contact-force solving, support continuity and more. It is not merged. Single files come over only after Dot says which are general, with credit in the commit.

## Shared contract

### Findings
Every check returns records with the existing keys `rule, verdict, shot, frames, expected, observed`, plus:
- `entity`: id of what was judged, or `a|b` for a relationship
- `evidence`: `measured` (from the artifact), `proxy` (a stand-in was used), `declared` (only the plan says so), `reviewed` (a named reviewer)
- `covered`: `[units judged, units required]`, with `unit` naming what is counted

Verdicts: PASS, FAIL, NEEDS REVIEW. **PASS needs `measured` or `reviewed` evidence and full coverage.** Proxy, declared, partial or missing evidence is NEEDS REVIEW at best. A check that raises is a FAIL. An empty input is never a PASS.

### Rule registration
Each gate module exports `REGISTRY`, a list of dicts: `id, family, purpose, applies_to, inputs, unit, tolerance, tolerance_source, department, severity, controls, faults`. `controls` and `faults` name tests. The central registry collects them; a rule with no control, no fault or no checker is itself a blocking finding.

### Movement: `motion-2`
```
{format:"motion-2", hz, seconds, units:"m",
 skeletons:{actor: skeleton file sha256},
 surfaces:[{id, points:[[x,y,z],...] convex and planar, normal, material}],
 samples:[{t, actors:{id:{joints:{name:[x,y,z]}, facing:[x,y,z]}}}],
 contacts:[{id, actor, part, target:{surface}|{actor,part}, t:[a,b], mode:"plant|slide|grip|touch|rest", reason}],
 events:[{kind:"impact|turn|fall|jump", actor, t:[a,b], reason}]}
```
Y is up. Contacts and events are claims from the plan. A gate measures them; it never takes them as proof. Checks run on every sample, not on export frames. Limits are per second, never per frame.

### Joint names
`pelvis spine1 spine2 chest neck head head_top`; for each side `L` and `R`: `clavicle shoulder elbow wrist hand hip knee ankle heel ball toe` and fingers `thumb1..4 index1..4 middle1..4 ring1..4 little1..4` (example `Lindex3`). Left and right are the character's own. Shoulders and hips are separate points on each side.

### Picture evidence: `parts-1`
```
{format:"parts-1", image:{path,sha256,width,height}, frame, t,
 parts:[{id, actor, name, side:"L|R|C", mask:{path,sha256}, order, landmarks:{joint:[px,py]}, expected:"visible|occluded|out", occluded_by:[ids]}]}
```
Masks and landmarks come from the renderer or an independent observer. The file says which.

### Tests
Suites are `regress/f1_*.py` and so on: each prints one line per case, exits non-zero on any failure, uses only made-up data, and finishes in about a minute.

## File ownership

| Worker | Worktree branch | Owns |
|---|---|---|
| Lead | `foundation-repair` | this file, `studio/run.py`, `studio/gateset.py`, `studio/policy.py`, merges |
| Coverage | `fr-coverage` | `studio/registry.py`, `studio/obligations.py`, `regress/f1_coverage.py` |
| Character | `fr-character` | `character/`, `regress/f2_character.py` |
| Checkers | `fr-checkers` | `gates/temporal.py`, `gates/support.py`, `gates/grasp.py`, `gates/timeline.py`, `regress/f3_checkers.py` |
| Picture and sound | `fr-evidence` | `gates/rendered.py`, `gates/soundtrack.py`, `studio/lineage.py`, `studio/repair.py`, `regress/f4_evidence.py` |
| Planner | `fr-planner` | `plan/story.py`, `plan/planner.py`, `plan/schema.py`, `plan/actions.json`, `regress/f5_planner.py` |

Nobody edits a file they do not own. A needed change elsewhere is written down for the lead.
