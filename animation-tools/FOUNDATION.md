# Foundation repair: roadmap and shared contract

Branch `foundation-repair`, from main `60dae44`. This amends the audit's ROADMAP.md with the owner's instructions of 2026-12-31. No production render until F1 to F6 are independently validated, the designs are approved and the owner agrees. No paid call or release.

## Milestones

A milestone closes only when its tests pass **through `studio/run.py`** and Dot or Astra has reviewed it. Status is kept here.

| # | Milestone | Done when | Status |
|---|---|---|---|
| F1 | **Complete gate coverage.** One registry of every rule; obligations generated from the project itself: every entity, relationship and time interval | an entity, rule or interval with no evidence blocks; every rule family has a valid control and a planted fault; nothing is skipped silently | in progress |
| F2 | **Character construction.** Four-view model sheet, anatomical rig with separate left and right sockets, hands, feet; assembled-character and articulation gate | detached boot, reversed thumb, extra or missing limb, swapped sides, open neck seam each block; a sound skeleton with bad assembly blocks | in progress |
| F3 | **Corrected checkers.** Time-based angular limits on every sample; finite support surfaces; signed surface contact; per-part picture evidence; sound cues | Dot's points A to E are tests; no value is checked against itself | in progress |
| F4 | **Lineage and approvals.** Every output bound to the exact inputs; stale approvals void; only approved designs | a changed sample, swapped asset or stale approval blocks everything after it | in progress |
| F5 | **Story to plan.** A chapter or typed story gives beats, state, shots, cameras, acting, contacts, connecting moments | The Last Step text and an unrelated story, frozen and held back from the engine's author, each give a plan complete in meaning (every event shown), not only in form; no scene name, time or position in the engine | in progress |
| F6 | **Plan to movement.** Actions (run, slip, brace, reach, grip, pull, release, recover) solved on the F2 rig in the world | both stories bake with the same code and pass F1 to F3 | waits for F2, F5 |
| F7 | **Repair loop.** A failure names rule, entity, frames, artifact, cause and department; only that is redone | a planted fault is routed, repaired, rechecked; attempts limited; then sent for review | in progress |
| F8 | **Rendering department.** Bloodshot reads approved layers only | it refuses unapproved input and cannot add choreography; approved skin and cloth deformation is allowed | waits for F1 to F6 |

24 fps is the baseline. 48 and 60 are export options sampled from the same movement.

## Work already elsewhere

Dot's local branch `dot/takeover-local-20261227` holds a declarative scene chain, contact-force solving, support continuity and more. It is not merged. Single files come over only after Dot says which are general, with credit in the commit.

## Shared contract, revision 2.1 (frozen 2026-12-31), with optional addition 2.2

Revised 2026-12-31 after Dot's review. Two rules run through all of it: **what is expected and what is observed come from different places**, and **every observation names exactly what it looked at**.

### Findings
Every check returns records with `rule, verdict, shot, frames, expected, observed`, plus:
- `key`: stable and unique (fields in 2.1, item 4). `entity` is an id, or `a|b` for a relationship.
- `units`: the exact list or ranges of units judged (sample indexes, frame numbers, part ids), with `unit` naming their kind. Never only a count. Coverage compares this set with the independently derived expected set: missing, extra and duplicate units are each reported.
- `evidence`: `{kind, artifact, sha256, checker, checker_version, source}`. `kind` is `measured`, `reviewed`, `proxy` or `declared`. `reviewed` also names the reviewer and holds only for that exact artifact hash.

Verdicts: PASS, FAIL, NEEDS REVIEW. **PASS needs `measured` or `reviewed` evidence and the full expected set.** Proxy, declared, partial or missing evidence is NEEDS REVIEW at best. A check that raises is a FAIL. An empty input is never a PASS.

### Rule registration
Each gate module exports `REGISTRY`, a list of dicts: `id, family, purpose, applies_to, inputs, unit, tolerance, tolerance_source, department, severity, controls, faults`, and `VERSION`. `controls` and `faults` name tests. A rule with no control, no fault or no checker is itself a blocking finding.

### Space and time
- Metres. Right-handed axes, Y up. A character's left is `up x facing`.
- Native time is a whole-number sample index: `t = index / hz`, hz a whole number or `[num, den]`. Samples run 0 to N **including both ends** (10 s at 240 hz = 2401 samples).
- Exported frames run 0 to N-1, **without the end** (10 s = 240, 480 or 600 frames). Frame n sits at `n / fps`; if that is not a native sample, the file is not exported.
- Every number is finite. Directions are unit length within 1e-3.

### Movement: `motion-3`
```
{format:"motion-3", hz, samples_n, basis:"rh-yup-m",
 skeletons:{actor:{path, sha256, species}},           rest shape, topology, local axes, joint limits live in that file
 surfaces:[{id, object, material, friction:{value|null, source}, local:[[x,y,z],...] convex and planar}],
 objects:[{id, static:true|false, transforms:[per sample position+rotation] or one}],
 presence:{actor:[{i:[a,b], state:"present|absent", reason}]},   covers every sample
 samples:[{i, actors:{id:{root:{p,q}, local:{joint:quaternion}, joints:{name:[x,y,z]}}}}],
 contacts:[{id, a:{actor, part, patch}, b:{actor|object, part|surface, patch}, mode:"plant|slide|grip|touch|rest",
            i:{approach, acquire, hold:[a,b], release}, load:{claim|null, unit}, reason}],
 events:[{id, kind:"impact|turn|fall|jump", actor, i:[a,b], reason}]}
```
- `patch` names a surface area fixed to that part, in the part's own coordinates, defined in the skeleton or object file. A part name alone is not a contact.
- `joints` must agree with `root` and `local` through the skeleton (forward kinematics); a mismatch is a FAIL.
- Broken or uneven ground is several convex surfaces. There is no endless floor.
- Contacts and events are claims. A gate measures them: signed gap and penetration, slip against the anchor fixed to the *other* object (also when it moves), load where stated. Unknown friction or load is NEEDS REVIEW.
- Checks run on every sample. Limits are per second, never per frame.

`motion-2` (the first version) may be read by a test helper that upgrades it; missing fields become NEEDS REVIEW, never a default.

### Joint names
`pelvis spine1 spine2 chest neck head head_top`; for each side `L` and `R`: `clavicle shoulder elbow wrist hand hip knee ankle heel ball toe`; fingers `index middle ring little` 1 to 4 = MCP, PIP, DIP, tip; `thumb` 1 to 4 = CMC, MCP, IP, tip. Example `Lindex3`. Shoulders and hips are separate points on each side. This is the human topology; another species needs its own approved topology file, named in `species`.

### Picture evidence: `parts-2`
```
{format:"parts-2", fps, shot, frame, i, image:{path, sha256, width, height}, bound_to:{motion, skeleton, camera, plan, layers:[{id, version, sha256}]},
 projection:{matrix 3x4, width, height},
 expected:{source:"plan+projection", parts:[{id, actor, name, side, state:"visible|partial|occluded|out", occluded_by:[ids]}]},
 observed:{source:"renderer|observer", observer:{name, version}, parts:[{id, amodal:{path,sha256}|null, visible:{path,sha256}|null, layer, landmarks:{joint:[px,py]}}]}}
```
- `expected` is derived from the skeleton's part list, the plan and the camera. `observed` never supplies it, and one file may not fill both.
- `amodal` is the whole part even where hidden; `visible` is what shows in the final picture. Hidden = amodal minus visible, and the named occluder must really cover it.
- All masks have the picture's size. `visible` is checked against the final picture's own pixels.
- Renderer labels alone do not prove fingers or contacts: those need an independent observer or a scoped review, else NEEDS REVIEW.

### Settled details (2.1)
Where these and the text above differ, these hold. A later change needs a new revision number and a notice to every worker.

1. **Clock.** `samples_n` counts both ends: indexes are 0 to `samples_n - 1`, duration is `(samples_n - 1) / hz` exactly. `hz` and `fps` are fractions `[num, den]`; a whole number n means `[n, 1]`. Times are compared as fractions, never as rounded decimals. Movement intervals `i:[a,b]` include both ends. Exported frame ranges `[a,b)` leave out the end. A shot has `start_i`; source and shot offsets are stated in samples. `parts-2` records `fps`, `shot`, `frame` and the exact `i`.
2. **Rotation.** Quaternions are `[w,x,y,z]`, unit within 1e-6. `q` and `-q` are the same rotation: compare by angle, and never read a sign flip as a turn. `local` turns the joint relative to its parent in the parent's axes; `root` places the pelvis in the world. The skeleton file carries `version`. Forward kinematics must agree with `joints` within 1 mm.
3. **Presence and visibility are different things.** `presence` says `present` or `absent` (existence). An existing actor has a state and joints on every sample, seen or not. Visibility is derived per frame from the camera and depth: `visible, partial, occluded, out`. It is never typed in as a reason to skip a check. A patch is a closed outline with a normal, owned by exactly one part, carried into the world by that part's transform.
4. **Finding key.** `rule | entity | unit id | artifact id | artifact version | fingerprint | sha256`, plus rule and checker version. `fingerprint` covers the parents, so changing something and then restoring the same bytes does not revive an old approval. `reviewed` needs a signed review through `studio/signer.py`, limited to that artifact and those units; a typed name is not a review. Tests make throwaway keys at run time. No real key enters the repo, and nobody signs for the owner.
5. **What cannot be seen is not measured.** An observer reads the decoded picture itself and never the renderer's labels. A fully hidden part has no observed landmark: record the projection and the occluder's mask as proof, verdict NEEDS REVIEW unless a rule accepts exactly that proof.
6. **Nothing is silently not applicable.** `NOT APPLICABLE` is a record with rule, entity, units and a typed reason. Hidden, unknown, absent and real holds each have a test, and a real hold passes.

### Revision 2.2: the empty plate (optional field of `parts-2`)
2.1 above is unchanged. Accepted by review as an idea; the checks below are not built yet.

- `plate: {path, sha256, made_from, removed}` is the same frame with nobody in it. `made_from` names the id, version, fingerprint and sha256 of the motion, camera, scene, light, effects, render settings and background layers. `removed` lists exactly the actor and part layers left out.
- It counts only when every parent in `made_from` is the one the judged frame has, for the same shot, frame and sample, with the same size and colour space, and when `removed` is checked against the layers on record. Anything else is FAIL; anything missing is NEEDS REVIEW.
- A plate and masks that both come from the renderer are not independent evidence of a part.
- A pixel is one of: observed (told apart from the plate and from its neighbours by an independent source), hidden (declared and shown to be), or ambiguous. Paint in the colour of the background is ambiguous. Ambiguous area is NEEDS REVIEW; no share of it may be rounded up to full coverage.
- Faults to plant: an extra hand or person in the plate, wrong frame, wrong camera, other shadow or occluder, a palette equal to the background, a hole filled with background colour.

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
