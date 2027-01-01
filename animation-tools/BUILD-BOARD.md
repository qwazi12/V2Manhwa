# Build board

## Current integration checkpoint — 2027-01-01 02:38 ET

This supersedes the historical December 31 table below as a status report for `dot/studio-integration`. The original board is preserved for traceability. **Studio code is in development; production is not approved.** No new sample, private media, provider usage, release, deploy or main-branch merge is authorized.

| Department | Implemented and verified in software/data tests | Still required before production |
|---|---|---|
| Source and planning | Exact independent source/reader records, native plan, chapter coverage and source obligations. Actual independently accountable disposable typed-source ordinary runner registered separate multi-location scene assembly, work roster and editorial join (technical 01 gates pass, 02 gates remain review). | Real series-source permission, independent readers/reviewer, unknown actions/locations and cross-location transport/elapsed time, measured narration. |
| Design and reusable assets | Native sheet/rig/articulation/pack routes and exact recurring location/prop source reference re-adoption, with stale/foreign scope refusal. | Actual approved character/design sheets and independent source/art/rig evidence; no past approval transfers automatically. |
| Movement / camera | Shared exact native clock; distinct actual numerical walking-to-stop and named-target turn controls, source effect/foot-clearance remeasured; no scene-specific actor IDs or target positions. Native source stage, movement and camera checks. | Actual source authority and independently calibrated force/torque/pressure; all unsupported actions remain held. |
| World / contacts | Independently checked bilateral feet, conservative continuous body collisions, body-to-finite-world and prop/solid-to-world sweep; exact source material/geometry and continuous path requirements; finite fracture and opaque/unknown material diagnostics. | Actual independently calibrated material and continuous envelopes. Ambiguous overlap/contact/force/lifecycle and actual visual effects remain held. |
| Drawing / visual finish | Exposure, exact typed art jobs/source layers, independent actual visual story and actor sequence review routes; ordinary-prop profile has a separate whole scene/prop layer proof. | Real approved art, qualified independent visual observer and source-specific image/geometry evidence. |
| Lighting | Independent finite source geometry/light calibration path; author-only light direction cannot pass physical light. | Actual qualified instrument, source lighting/material measurements and independent actor/scene shadow evidence. |
| Sound | Source cue/completeness/ambient checks, exact local rights and independent listening/master scope; separate narration and diegetic speech obligations. | Actual approved sound assets and independent listening; no soundtrack, speaker or cue inferred from absence. |
| Render / final | Explicit regular, optical, and ordinary-prop profiles; prop profile separately requires verified visual-only evidence, exact mixed master, independent decoded RGB/PCM and complete audiovisual playback at each native delivery rate. Generic release remains held. | Real qualified local renderer/codec and independent source/actual audiovisual reviewer, then separate owner playback/release authority. |
| Scheduling / repair / accounting | Exact durable per-stage attempts, fresh current evidence/cache, bounded retries, assignment takeover without duplicate claims, known vs unknown timing/cost. | Actual operational throughput/accepted-art cost benchmark; 24–32-hour chapter delivery target not established. |

Recent independently rerun evidence: Claude QC7 17/17 on its exact pinned revision, one metric candidate omission found and fixed in the current source worker/gate/preflight; current 15/15 targeted and 3/3 route controls. Frozen 52/52 native motion, world and scheduler/desk tests; 23/23 frozen swept solids/world authority/profile tests; actual ordinary multi-location source→scene assembly→work roster→editorial join ran and was independently rechecked via the shared runner. These counts are separate runs, not a claim that every registered check passed. No actual media witness, real source calibration, live owner key or final artistic approval has been produced.

Additional integrated commits: `860db020` independently wraps swept world clearance with exact current source calibration; `577eecd0` exposes recorded whole-playback defects to the existing retake desk without automatic claims or reruns; `0dadebb3` and `78e30379` optimize static read/registry traversal (measured metadata-only source graph 75.57s → 28.96s, exact 2,376 finding records unchanged in independent frozen comparison). `f534ebd1` adds advisory source-native renderer profile selection logic; the advisory-only diagnostic producer is now wired (`8784a24c`). `d299d84e` resolves exact current input roles from source/reader/plan and materializes only safely witnessed metadata stage declarations. Desk adoption is now read-only and exact (`97f244de`), no auto-execution. Independent actual native camera tests identified whole-path directional deviation that endpoint checks missed; 17/17 camera controls passed after repair. Persistent actor condition across absence, character hair/appearance/wardrobe changes, and prop/location source changes no longer silently reuse stale records. Frozen current character 24/24, department resolver 2/2; frozen world/actor/environment 55/55 and corrected bearing/desk/source tests 30/30; frozen camera including native fixed-side axis and exact force route declaration 20/20. New native actor presence now checks exact source clock including terminal even if motion and tracks mutually agree on the wrong offscreen state. Environment drawing jobs independently reconcile stage/motion/owner rosters so props cannot be hidden in scenery (frozen source/actor/environment job batch 27/27). Independently measured finite bearing proof now requires exact retained raw mass/geometry/pressure evidence, with numerical fixture only (not authority). The acyclic grounded-turn work/review/authority worker is implemented; source-qualified WORK/REVIEW/KIND have exact ordinary metadata routes and independent force source review, with no production authority granted. Downstream guard integration and possible circular late source approval dependency remain under review. Source-independent fixture trajectories improved torque failure count but do not clear the remaining measured model limits. Frozen f534ebd1 17/17 targeted source/explicit-place/profile/retake/force model tests, 8784a24c 11/11 routed renderer/receipt/retake tests. The frozen 599 policy-pair audit had zero module/checker/taxonomy errors, 459 deferred or absent control/evidence gaps (131 test metadata, 328 deferred evidence), 88 signer holds and 52 missing legacy/conditional routes. The exact counts are 131 + 328 + 88 + 52 = 599; the audit does not label those unverified routes as passed. Grounded turn force diagnostics show current model infeasibility at 150 and 39 ticks across two independent test morphologies, so the force gate remains held. No inferred source calibration is treated as measured authority.

The policy registry distinguishes wired machine routes, human decisions, and explicitly not-built routes. A routed checker is not a passed check. A numeric fixture is not a production scene. A signed diagnostic is not a source/art/release grant. A full chapter runtime is not extrapolated from tiny fixture times.

---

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
