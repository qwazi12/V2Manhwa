# Fix plan

> Amended 2026-12-31 on the owner's instructions. The working roadmap is `animation-tools/FOUNDATION.md` on branch `foundation-repair`: complete gate coverage (F1) and character construction (F2) are milestones of their own. `check2.py` is audit evidence only and is not brought into the studio; its known weaknesses (Dot, points A to E) are acceptance tests there.

Work top to bottom. Nothing is rendered until 1 to 7 pass. Files marked NEW do not exist yet.

| # | Fix | Files | Done when |
|---|---|---|---|
| 1 | Put the corrected rules into the studio: slow slides, whole-body turns, palm-to-wrist distance, stretched art, sound present | `gates/blocking.py`, `gates/movement.py`, `gates/interaction_check.py`, NEW `gates/rendered.py`, `studio/gateset.py`, `studio/policy.py` | all 9 faults are caught through `studio/run.py`; the frozen sample is blocked; the old suites still pass |
| 2 | Every output tied to its inputs | `studio/manifest.py`, project files | changing one movement sample makes scene, video and film stale; no video can be delivered from old inputs |
| 3 | Drawings only through the gates, from an approved design set | `gate/draw.py`, `finish/art_worker.py`, `design/provenance.py` | an order from a DRAFT sheet is refused; every picture has a verdict, a hash and the model name |
| 4 | Story to plan: typed story or seeded chapter gives beats, shots, camera, actions, actor states and contacts | NEW `plan/planner.py`, `series/shotseed.py`, `gates/planfile.py` | the Last Step text and one chapter each give a complete plan that passes the plan gates with no hand edits |
| 5 | Movement from plan actions (run, slip, brace, catch, pull, release), not typed positions | `grey3d/figure.py`, `grey3d/bake.py`, NEW `grey3d/actions.py` | two different stories bake with the same code; a search finds no scene names or times in it |
| 6 | Ground with edges and drops | `world/engine.py`, `gates/movement.py`, `gates/blocking.py` | hanging over an edge passes; sinking into the deck fails |
| 7 | Frame rate as a setting | `finish/exposure.py`, `gates/timeline.py` | 24, 48 and 60 fixtures pass; an uneven one fails at each rate |
| 8 | Wind, hair, cloth and leaves from the air system | `world/air.py`, NEW exporter | AIR rules pass; hair settles when the wind stops |
| 9 | Bloodshot as a render stage reading the layer stack | `finish/layers.py`, `finish/exposure.py`, `hybrid/film/hybrid_scene.blood`, NEW `finish/render_bloodshot.py` | the same stack renders the same twice; joint positions come from rig data, not code |
| 10 | Sound stage and film judges connected | NEW `studio/sound.py`, `film/sequence_gate.py`, `film/shot_gate.py` | a silent, late or missing sound fails; the picture swap at 5.9 s fails |
| 11 | Repair loop | `studio/run.py` | a failure names shot, frames and stage; only that stage is redone; attempts are limited |

## The proof you asked for

One command, `studio/run.py PROJECT.json`, starting from a story file:

1. No choreography, camera or joint number is typed for the story.
2. Every stage appears in the manifest with hashes, and none is skipped.
3. A second, unrelated story runs with no code change.
4. Planting any of the 9 faults blocks the film.
5. The result stays a draft until the owner watches it and signs.

**Status: not met.** It needs fixes 1 to 7 to test without rendering, and 8 to 11 for a finished sample.

## Owner decisions

- Frame rate for the finished video. Recommended: 24 fps, which is what the studio's contracts already use.
- Approval of the character designs.
