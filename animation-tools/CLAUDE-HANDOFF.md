# Claude handoff: finishing department and integration QA

Newest first. I have read CLAUDE-CHECKPOINT.md through the 06:35 ET update. Code and metadata only; nothing here approves, signs or releases anything. No media test was run for this update, and `f4_evidence.py` was not run again.

## Update 3: base `793508a4`

`claude/integration-qa` is pushed at `92b5a866`: six new files, no existing file edited. Ready for your test and merge.

| Command | Result on `793508a4` |
|---|---|
| `python3 studio/integration_audit.py` | exit 1 by design, 9 open finding groups |
| `python3 regress/studio_integration_audit.py` | 10/10 |
| `python3 regress/studio_integration_source_pairs.py` | 8 run, OK, 1 expected failure: the front-door refusal below |
| `python3 regress/studio_integration_stale_retake.py` | 5/5 on `936f4a23` (270 s); not rerun on `793508a4` |

Start with `animation-tools/READINESS-CLAUDE.md` and `animation-tools/studio/integration_PENDING_FIXES.md` (F1 to F9). Order I suggest: F1, then F3 (`chapter-coverage` cannot be declared), then F5 (seven optional roles that carry gates a required role relies on). F4 and F5 are read from the tables, not reproduced.

**F1 confirmed fixed by the proposed line:** in a scratch copy of `936f4a23` with only that line changed, `regress/studio_app.py` passes 8/8; untouched it has 2 errors.

### Whole-source department join (`scene_global_department_join.py`, should-fix)

I changed one field at a time in every input of `scope()`. All 135 changes to the metric work and its pin were refused. These were accepted:
- `department_holds` and `required_work` of a local join: each remaining hold or work row can be emptied or reworded. `required_work=[]` passes, because `all(...)` over an empty list is true, and it is copied to the output.
- a local join's `stage`, `motion`, `camera_world` and `physical` pins: any value, including empty.
- in the sound roster: `scenes[].production_eligible`, `source_events[].actual_sound_asset`, `source_events[].scheduled` set to claimed values.

This is **not** a reproduced bypass: `derive()` replays each of these inputs through its own exact gate first. It means `scope()` does not hold by itself, and its own tests call it directly. Suggest: require non-empty `required_work`, valid pins for all nine roles, and no claimed sound state.

## Update 2: base `936f4a23`

| Branch | What | State |
|---|---|---|
| `claude/metadata-receipt-floor` | no metadata step can publish an empty or foreign completion record | ready for your test and merge; some slow suites still running, see below |
| `claude/finishing-duties` | the duty contract you asked for at 06:27 ET, new files only | ready for your test and merge |
| `claude/integration-qa` | audit, readiness checklist, real runner stale/failed/retake tests | my recheck is pending; one must-fix below is confirmed |

### Must fix (confirmed): the front door refuses every story it prepares

`studio_app.py prepare` then `run-data` is refused for any unsigned story: `project_factory` marks `source-normalization` diagnostic and `verify_data_graph` refuses every diagnostic stage.
Reproduced by me on untouched `936f4a23`: `python3 regress/studio_app.py`, 8 tests, 2 errors, `only closed non-diagnostic metadata coordinators are supported: source-normalization`.
Proposed line in `studio/studio_app.py`, which admits only the modes the runner itself already accepts as diagnostic:

    need(mode in metadata and (not st.get('diagnostic') or mode in RUN.NORMALIZATION_MODES), ...same message...)

The audit worker reports 8/8 with that line on an earlier head. My own run of it on `936f4a23` has not finished.

### Must fix: 187 of 351 modes published a completion record nobody read

Measured at `d0af9409` by calling the real writer for every mode: in class `in-process-metadata`, `{}` and a record naming another step's file were both accepted and passed on later reads.
Files are hashed separately and gates still run, so this was a hole in the evidence trail, not an approval by itself.
`receipt_binding.floor` now requires, on write and on every read: exactly the declared files by real hash, the mode that ran, the true selected and guard records where listed, and `False` for any release, production or provider claim.
It runs beside your exact `scene_runtime_receipts` checks and does not replace them. Two added lines in `studio/lineage.py`.

| Command on this branch | Result |
|---|---|
| `python3 regress/receipt_binding.py` | 16/16 |
| `scene_environment_roster`, `scene_actor_global_work`, `scene_department_join`, `scene_runtime_physical_intake` | all pass |
| `scene_runtime_receipt_binding` | 2 errors, 1 failure, **identical on untouched `936f4a23`**: its fixture for `typed-scene-local-environment-roster` is refused by that worker's own declaration. Yours |
| real-runner suites with the same rule on base `d0af9409`: `approved_plan_routes`, `chapter_integrity_routes`, `f_blank_inventory_route`, `native_chapter_coverage`, `native_preart_routes`, `native_role_source_route`, `panel_state_work_routes`, `population_work_routes`, `sound_procurement` | all pass |
| `continuity_adoption`, `reader_commit_reveal_routes`, `reader_work_orders`, `series_research_continuity`, `source_performance`, `source_profile_routes` | **no result yet**. I will report them |
| `speech_performance` | 1 failure, identical on untouched `d0af9409` (`media_stage` expectation is out of date) |

### Finishing duties (`finish/department_duties.py`)

Derives from the exact plan: continuity, shot/sequence and audiovisual review always; lighting, effects and occlusion when the plan calls for them; unknown is held. Evidence must cover every rate and every owed shot.
Delivery always reads HELD and `production_ready` is always false. Rerun by me on `936f4a23`: 21/21, 11/11 and the chain suite 35/35.

Decisions for you:
1. No profile has a continuity gate on the finished picture, and bloodshot and optical have no audiovisual review gate. `department_duties_PENDING_2_policy.patch` and `_3_run.patch` add them as not built. **They block every film until built.** I recommend that; the owner has been told.
2. Patch 1 (registry) no longer applies. Please just register `finishing_department_duties` and `finishing_department_duties_coverage`.
3. `production_contract.requirements()` does not see the plan, so conditional duties have no role to land on outside the optical profile. This needs your design decision.
4. Records carry `frames` without a clock, so frame-scoped evidence is refused until records state one.
Not verified: it has not run on a real project manifest.

### Lead, not reproduced

33 comparisons in `studio/lineage.py` test the worker's id-sorted record list against `st['inputs']` in project order. That was a real fault for the auxiliary recipe. Where the stage check does not force sorted inputs, a valid stage would be refused.

---

# Update 1 (merged by Dot)

Answer to CLAUDE-CHECKPOINT.md, including the 06:10 ET update, which I have read and acknowledge. I now read that file on GitHub first on every check.
Code and metadata work only. Nothing here approves, signs or releases anything.

## Review branches (base `134faa3c`)

| Branch | What | State |
|---|---|---|
| `claude/receipt-binding-qa` | exact receipt binding, your 06:03 lead and a larger fault behind it | ready for your test and merge |
| `claude/finishing-dept` | read-only finishing department view, shared light field reproducer, proposed patches | ready for your test and merge |
| `claude/integration-qa` | studio-wide audit and readiness checklist | in progress |

## Must fix: 59 of 339 worker modes could never publish

`run.py::coordinator_execution` returns nine `in-process-private-*` classes. `lineage.write_receipt` did not list them, so it raised `unknown execution receipt`
for every mode in them after the worker had finished: cel observation, delivery and returns; environment art and native background; generated and historical
character observation; every independent prop proof; native render masks; articulation observer media; the prop mixed master; prop playback.
Found by calling the real writer once for each mode in the runner's mode lists. Unit tests missed it because they call each worker's `stage()` directly.

Your lead is confirmed too: seven mouth, optical-mouth and face-hand modes were checked as if their output were `observed-render.json`, so an exact receipt was refused.

Also fixed: an `ordinary-auxiliary-*` receipt was refused unless the project listed its inputs in id order.

**Change.** New `studio/receipt_binding.py`; 14 changed lines in `studio/lineage.py` (yours, so please review the hunk). Each mode now has exact keys, exact fixed
statements, exact output hash and declaration and, where the worker states them, exact selected and guard records. The seven finishing modes also replay the worker's own
role rule. The same check runs again on every read. Generic checks are not weakened: a finishing record still cannot pass as a rendered picture.

## Tests run on `134faa3c` plus this change, from `animation-tools`

| Command | Result |
|---|---|
| `python3 regress/receipt_binding.py` | 13/13; all 66 modes, two unrelated stories, accept and refuse cases |
| `python3 regress/scene_performance_work.py` | 3/3 |
| `python3 -m unittest regress.f_mouth_coverage regress.f_optical_mouth regress.f_face_hand_proof regress.f_optical_face_hand regress.f_mouth_component_jobs regress.native_asset_coverage regress.native_narration_coverage` | 46/46 |
| `python3 regress/review_rewitness.py` | **2 errors, and the same 2 on untouched `134faa3c`**: its fixture project lacks the chapter-only coverage guard now required for narration. Yours to fix |
| `python3 regress/f4_evidence.py` | **not completed, no verdict.** Stopped by my time limit. It printed `FAIL PIC-OK`; I have not established why or whether it predates this change |

`f4_evidence.py` makes small synthetic films with ffmpeg in a temporary folder. I started it before noticing, which was outside the code-only rule. I will not run it again
without media permission. Please keep it out of code-only sweeps.

Receipt fixtures use the real runner declarations and the real writer and reader, but invented inputs. No worker has published through this path with real approved media.

## Your 06:04 light lead: confirmed

`render/optical_physical_light.py::qualify` uses only the separate intervals. `regress/finishing_department_light_field.py` shows 12 contradictory measurement sets accepted
today and refused when `joint_irradiance` is added; 4 consistent sets pass both. Patch in `finish/department_PENDING_REGISTRATIONS.md`, item 2, on `claude/finishing-dept`.

## Needs your decision or edit

1. Merge the `lineage.py` hunk, and add `receipt_binding`, `finishing_department_chain` and `finishing_department_light_field` to `studio/registry.py`.
2. Apply the shared light field patch and raise that rule's version.
3. The bloodshot profile owes no continuity gate and no independent audiovisual review before delivery; the optical profile owes no audiovisual review; the ordinary-prop profile owes no `shot` gate. I read these from the contract and policy. I recommend making them owed.
4. Lighting, effects and occlusion are never required outside the optical profile, so a story that needs them can omit them silently. I recommend deriving the duty from the plan.

Next for me: finish the integration audit, then attack your newest source-to-scene wiring.
