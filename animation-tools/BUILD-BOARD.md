# Build board

One table for the whole studio. Updated by the lead at every merge. Contract and milestones: FOUNDATION.md.

States: **MISSING** no code. **BUILT** code and its own tests. **INTEGRATED** runs through `studio/run.py` in the project-level suite. **VERIFIED** independently attacked and accepted. A green suite alone is BUILT, nothing more.

Last update: 2026-12-31 17:35 ET.

| # | Capability | Files | Branch | Owner | Needs | Accepted when | State |
|---|---|---|---|---|---|---|---|
| A1 | Series research and canon | `series/` | foundation-repair | lead | - | canon facts carry citations into the plan | BUILT (old pipeline only) |
| A2 | Story reader and planner | `plan/story.py planner.py schema.py` | fr-planner | planner worker | - | no silent loss on unseen stories; blocks name exact words | BUILT (`a83cb93`); who-did-it fixed, 165 of 165 and six unseen stories re-run by lead: no wrong person at exit 0; the built-in reader still blocks or questions nearly all free text |
| A3 | Two blind readings compared | `plan/readings.py` | fr-planner | planner worker; Dot is second reader | A2 | any disagreement blocks; agreement still needs signed review | BUILT (`plan/readings.py`); agreement is only NEEDS REVIEW until a signed review; waiting for Dot as second reader; no reviewer enrolled |
| A4 | Narration timing (words to beats) | `narration/align.py`, `regress/f5_narration.py` | foundation-repair | Dot (claimed 16:55) | A2 | measured word times drive shot lengths | BUILT by Dot (`fd8421b`); 20 of 20 re-run by lead; not wired; not attacked |
| B1 | Old data to motion-3, exact clock | `grey3d/motion3_clock.py motion3_coordinates.py motion3_conversion.py`, `regress/f6_clock.py f6_coordinates.py f6_conversion.py` | foundation-repair (from dot/f6-compatibility `5c583b0`) | Dot | - | lead and Astra attack it | BUILT; Astra found extreme-number faults, Dot fixed (`382491d`), lead replayed them: refused; Astra recheck pending; not wired |
| B2 | Movement solver, plan to motion-3 | `motion/solve.py actions.py stage.py` | fr-motion | motion worker | C1, A2 | two stories solve with the same code and pass D2 | started |
| B3 | Action library | `motion/actions.py` | fr-motion | motion worker | C1 | each action has a valid control and planted faults | started |
| B4 | Background people, props, wind on hair, cloth, leaves | `world/motion3_air.py`, `regress/f6_air.py` (new); `world/air.py` (old) | foundation-repair | Dot (claimed 16:55) | B2 | off-screen people keep state; one wind drives everything | BUILT by Dot (`ae7a55c`); 16 of 16 re-run by lead; not wired; not attacked; background people still missing |
| B5 | Camera from the plan | `motion/camera.py` | fr-motion | motion worker | A2, B2 | subject framed, line of action kept, depth and parallax | started |
| B6 | Grey preview from registered movement | `motion/preview.py` | fr-motion | motion worker | B2 | made only from files on record | started |
| C1 | Skeleton and rig | `character/skeleton.py` | fr-character | character worker | - | review faults block | BUILT, repaired (`ce272f1`), 168 of 168 re-run by lead; Astra's original probe re-run: former passes now FAIL or NEEDS REVIEW except the half-pixel case inside the test scene; re-attack pending |
| C2 | Model sheet gate | `character/sheet.py` | fr-character | character worker | - | only owner-approved sheets count | BUILT, repaired (`ce272f1`); sizes measured in the sheet pictures; re-attack pending |
| C3 | Character and prop packs on the rig | `assets/pack.py`, `regress/c3_pack.py` (format and made-up fixtures only) | Dot's branch | Dot (given 17:07) | C1, owner-approved designs | parts, sides and versions bound | MISSING |
| C4 | Drawing worker | `finish/art_worker.py art_actors.py` (old) | foundation-repair | integration worker (adapter) | C3, B2 | draws from motion-3 and packs only | BUILT for old data |
| D1 | Coverage: everything owed is checked | `studio/registry.py obligations.py` | fr-coverage | coverage worker | - | Dot's 9 faults block | BUILT, review failed, in repair |
| D2 | Movement, support, grip, timing gates | `gates/temporal.py support.py grasp.py timeline.py` | fr-checkers | checkers worker | - | Dot's and Astra's faults block at 120, 240, 480 Hz | BUILT, review failed, in repair |
| D3 | Finished picture and sound gates | `gates/rendered.py soundtrack.py` | fr-evidence | evidence worker | D4 | Astra's faults block; contract 2.2 built | BUILT, repaired (`763c98f`), 148 of 148 re-run by lead; contract 2.2 built; re-attack pending; tested on small made-up pictures only |
| D4 | Trusted picture observer | `studio/observer.py observe.py` | fr-evidence, fr-integration | evidence and integration workers; real observer: Dot (first trial: 10 of 11 planted faults flagged on 24 made-up pictures, cannot name body parts, not enrolled; acquisition step `observer/` built by Dot `675dbf2`, review aid only) | - | list empty; only runner-made receipts count | in progress; no real observer exists |
| D5 | History of every file | `studio/lineage.py` | fr-evidence | evidence worker | - | forged receipt blocks | BUILT, repaired; run receipts NOT yet wired into the runner (integration); receipts unsigned: a writer to the output folder can forge everything together |
| D6 | Repair loop | `studio/repair.py` | fr-evidence | evidence worker | D1 | proof on the exact failed units only | BUILT, repaired (`763c98f`); proof required on every failed unit, new version, current checker code; re-attack pending |
| E1 | Exposure sheets from movement | `finish/xsheet.py` | fr-finish | finishing worker | B2 | real drawing cadence; holds declared | started |
| E2 | Layer lists | `finish/layers.py` (old) | fr-finish | finishing worker | E1, C3 | every layer bound to part, side, version | BUILT for old data |
| E3 | Backgrounds | `finish/backdrop.py` (old) | - | unassigned | world | made from the world on record | BUILT for old data |
| E4 | Sound plan from physical events | `finish/soundplan.py` | fr-finish | finishing worker | B2 | each cue timed by a contact or event on record | started |
| E5 | Render department (Bloodshot as one backend) | `render/` | fr-finish | finishing worker | E1, E2 | refuses anything unapproved; adds no movement | started (contract and refusal only) |
| E6 | Assembly and encoding | `finish/assemble.py` | foundation-repair | integration worker | E5, E4 | 24, 48, 60 from one movement; exact clock | BUILT for old data |
| F1 | One runner, signing, manifest, release guard | `studio/run.py manifest.py signer.py` | fr-integration | integration worker | - | M0 and M1 pass again; all gates routed | INTEGRATED before; 96 of 102 on this branch |
| F2 | Project-level suite (everything together) | `regress/f_all.py` | fr-integration | integration worker | all | every planted fault blocks through the shipped runner | in progress |
| F3 | Asset reuse and cache | `series/reuse.py` (old) | - | unassigned | C3 | only changed art is remade | BUILT for old data |
| F4 | Time and cost accounting | - | - | unassigned | F1 | each run reports time per stage and spend | MISSING |
| K | Physics kernels | `world/contact_wrench.py` and five more | foundation-repair | Dot (author) | - | - | VERIFIED as an import (106 of 106, run by both sides) |

## Critical path

1. D1 to D6 repaired, wired (F1, F2), attacked again by Dot and Astra.
2. A2 and A3: planner stops losing meaning; Dot reads blind; then the sealed story.
3. B1 (Dot) and B2, B3, B5: both stories become movement and pass D2. Grey preview B6.
4. **Owner:** approve character designs and a render. Nothing below starts production art before that.
5. C3, C4, E1 to E6 with D3 and D4 on one hard shot, in one runner call.
6. The Last Step at 24, 48 and 60. Then an unrelated story with no code change. Then a chapter segment with measured time and cost.

## Measured progress (30 capabilities)

VERIFIED 1. INTEGRATED 1 (and it regressed). BUILT 14, of which 6 failed review and are in repair. In progress or just started 10. MISSING 4.
Delivery steps 1 to 7 of the owner's directive: none complete.
