# Existing components against the sample

Evidence for "not called": `hybrid/last_step/` has no import of, or command to, these files. The single exception is noted.

| Component (file) | Main functions | Purpose | In the sample | What was done instead | Better or worse | Needed |
|---|---|---|---|---|---|---|
| Runner (`studio/run.py`) | `run`, `load` | order stages, block bad or stale work | bypassed | `make.py` | worse: no blocking, deletes old finals | fix 2 |
| Manifest (`studio/manifest.py`) | `fingerprint`, `guard`, `promote` | record what came from what | bypassed | `receipt.json` | worse | fix 2 |
| Gate routing (`studio/gateset.py`, `policy.py`) | `run_gates`, `routed` | which gates each file must pass | not used | 11 checks | worse | fix 1 |
| Release (`studio/signer.py`) | `stamp`, `verify` | owner signature | not used, nothing released | DRAFT label | same | keep |
| Intake, registry, seed (`series/`) | `manifest`, `seed` | chapter to assets and draft shots | not used | typed story read by Claude | gap: typed stories are not supported | fix 4 |
| Coverage (`plan/coverage.py`) | `coverage` | no story panel lost | not applicable, no panels | none | none | fix 4 |
| World (`world/engine.py`, `qa.py`) | module scripts | places, scale, contact surfaces | not used | typed positions | worse | fix 6 |
| Air (`world/air.py`) | `simulate`, `check` | wind on hair, cloth, leaves | replaced | curves in `dress.py` | worse: hair faults | fix 8 |
| Design (`design/provenance.py`) | `problems`, `measure` | approved, sourced designs | bypassed; DRAFT sheets reused | folder of drafts | worse | fix 3 |
| Drawing gates (`gate/draw.py`, `plan_gate.py`, `image_gate.py`, `lock.py`) | `draw`, `check`, `need_pass` | no drawing before or after a failed check | bypassed; `ask()` from `gate/common.py` reused | `draw.py` | worse | fix 3 |
| Movement (`grey3d/figure.py`, `bake.py`) | `ik`, `lerp`, bake script | rig and baked movement | replaced | `move.py` | mixed: 240 samples a second is better, typed choreography is worse | fix 5 |
| Camera (`grey3d/cam.py`, `camera_gate.py`) | `path`, `shot`, `run`, `verdict` | planned, checked camera | replaced | `SHOTS` in `stage3d.py` | worse: no reasons, no check | fix 4 |
| Bake gates (`gates/*.py`, `joint_check.py`) | `check`, `events`, `measure` | movement, blocking, contact, timing, continuity, actors, composition | not used | 6 of the 11 checks | worse | fix 1 |
| Guides (`finish/guides.py`) | `build` | drawing guides from movement | not used | none; hand close-ups not tied to the skeleton | worse | fix 3 |
| Drawing worker (`finish/art_worker.py`, `art_actors.py`) | `sheets`, `keyed`, `check` | drawings that match guides | replaced | cut-outs bent over the skeleton | mixed: fast and steady, but stretched | fixes 3, 9 |
| Exposure (`finish/exposure.py`) | `problems`, `per_frame` | how long each drawing is held | not used | 12-a-second face changes | partial idea kept, not recorded | fix 7 |
| Layers, assemble (`finish/layers.py`, `assemble.py`) | `composite`, `export`, `build` | layer stack, proven export | replaced | Bloodshot scene file | better speed and quality of drawing; worse tracing | fix 9 |
| Observer, sequence (`qa/`) | `observe`, `check` | measure finished drawings | not used | none | worse | fix 10 |
| Film judges (`film/sequence_gate.py`, `shot_gate.py`) | `gate` | judge moving pictures | not used; not connected in the original either | none | worse | fix 10 |
| Mistake library (`regress/`) | `rules` in `run.py` | old faults stay fixed | not used | none | worse | fix 1 |
| Sound (`film/sound.py`) | `band`, `add` | sound; no gate exists | replaced | `sound.py` | not compared | fix 10 |

## The owner's earlier animation rules

| Rule set | Where it lives in the studio | In the sample |
|---|---|---|
| Anatomy and biomechanics before any image | `gate/plan_gate.py`, `gate/image_gate.py`, `joint_check.py` | BYPASSED for drawings; joints checked only in this audit, FAILED |
| World building and physical interaction | `world/`, `gates/interaction_check.py` | NOT RUN; contact FAILED afterwards (no load on the second grip) |
| Movement continuity across frames | `gates/continuity.py`, `film/sequence_gate.py` | NOT RUN; the hand swap and the instant turn would need `sequence_gate.py`, which was never connected |
| Spatial blocking in grey first | `gates/blocking.py`, `grey3d/` | PARTIALLY FOLLOWED: a grey preview was made, but not judged; blocking FAILED afterwards |
| Library of past mistakes | `regress/` | NOT RUN |
| Studio order: layout and movement approved before drawings | `studio/run.py` stages | BYPASSED: the first nine drawings were ordered before the choreography existed |
| 24 fps finish, 8 to 24 drawings a second | `finish/exposure.py` | NOT RUN. 48 and 60 fps were the owner's request for this test |
| Only approved designs | `design/provenance.py`, `gate/lock.py` | BYPASSED: DRAFT sheets |

## M0 to M4

Suites re-run on clean original code: M0 5 skipped (need private files), M1 102, M2 56, M3 91, M4 96 passed, none failed. So the foundation works; the sample did not use it.

## Which gates ran, which were replaced, which were never connected

- **Ran while making the sample:** none.
- **Loosely replaced by the 11 checks:** contact (`grip-*`), foot sliding (`feet-planted`), floor (`floor`), limb length (`limb-lengths`), speed (`no-teleport`), delivered frame count (`video-*`).
- **Nothing in their place:** joints, camera, balance, stopping distance, continuity, actors, composition, designs, drawings, exposure, layers, wind.
- **Never connected, even in the original runner:** `design/provenance.py`, `finish/*`, `world/air.py`, `qa/*`, `film/sequence_gate.py`, `film/shot_gate.py`, `gate/*`.
