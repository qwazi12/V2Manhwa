# Integration QA: pending fixes in files this lane does not own

Every item needs a change in an existing file owned by another lane. Nothing here has been applied.
Each item says whether it was observed (a command reproduces it) or inferred (read from tables; confirm before acting).
Base of the measurements: `dot/studio-integration` at e35e2872. Commands run from `animation-tools`.
Re-measured at 936f4a23: all nine items still reproduce (F7 is 100 of 702 there).
Re-measure at any time with `python3 studio/integration_audit.py` (exit 1 while anything below is open).

## Must fix

### F1. The front door refuses the graph its own factory prepares (observed)

`studio_app.py prepare` followed by `studio_app.py run-data` cannot run for any story whose source is not yet owner-signed,
which is every new story. `project_factory.create` emits the `source-normalization` stage with `diagnostic: true`
(it is only non-diagnostic when the source is accountable), and `studio_app.verify_data_graph` refuses every diagnostic
stage. The runner itself accepts exactly this stage: `run.coordinator_mode` admits a diagnostic coordinator when its mode
is in `run.NORMALIZATION_MODES`.

Reproducer (existing suite, no new code):

    PYTHONDONTWRITEBYTECODE=1 python3 regress/studio_app.py
    # Ran 8 tests: 2 errors
    #   test_prepare_then_actual_data_run_not_production
    #   test_composed_actual_runner_blocks_missing_design_roles
    # Held: only closed non-diagnostic metadata coordinators are supported: source-normalization

Also kept as an expected failure in two unrelated stories:
`regress/studio_integration_source_pairs.py::test_front_door_accepts_the_graph_its_own_factory_prepared`.
When the fix lands that test reports an unexpected success; remove its `expectedFailure` mark then.

Proposed patch. It admits only the modes the runner already admits as diagnostic; every other diagnostic stage is still refused.

```diff
--- a/animation-tools/studio/studio_app.py
+++ b/animation-tools/studio/studio_app.py
@@ -64 +64 @@
-            need(mode in metadata and not st.get('diagnostic'),'only closed non-diagnostic metadata coordinators are supported: '+st['id'])
+            need(mode in metadata and (not st.get('diagnostic') or mode in RUN.NORMALIZATION_MODES),'only closed non-diagnostic metadata coordinators are supported: '+st['id'])
```

Checked in memory only (the file on disk was not changed): with this one line the existing `regress/studio_app.py`
was re-run against the patched source; result is recorded in `READINESS-CLAUDE.md` under "Tests run".
A data run of either new story then reaches the runner and ends `DATA_RUN_BLOCKED`, exit 3, with the release blocked
on DRAFT and NEEDS REVIEW rows, which is the correct state for an unsigned story.

## Should fix

### F2. No front-door path reaches the release guard (observed, static)

All four runner calls made by the front door pass `release=None` (`studio_app.py` two calls, `production_launch.py` two calls;
listed with line numbers by `integration_audit.py --json` under `front_door.runner_calls`). Release exists only as
`python3 studio/run.py PROJECT.json --release FILE_ID DEST`. That command does re-run every gate and the guard, so nothing
is unguarded; the gap is that "one studio command" stops before release and the operator must know the second command.
Proposal: either add a `release` subcommand to `studio_app.py` that calls the same `RUN.run(..., release=(id,dest))` after
`prepared()` and the production authorization checks, or state in RUNBOOK.md that `run.py --release` is the only way out.
No diff is offered: the choice of authority checks for that subcommand belongs to the owner of `studio_app.py`.

### F3. One required role cannot be declared by `department_graph` (observed)

`chapter-coverage` (planning, native character modes, 24 role instances over the 52 profiles) maps to coordinator mode
`chapter-coverage`. The runner knows the mode; `department_graph.declaration` answers "unknown fixed production department mode".
The role can only be reached by a hand-written project stage. Reproducer:

    python3 studio/integration_audit.py --json   # roles.not_declarable == ["chapter-coverage -> chapter-coverage"]

Nine further runner modes are equally undeclarable but no contract role uses them (`orphan_modes.not_declarable`):
chapter-native-episode-world, -local-plan, -placement, -scene-bundle, -scene-world, -schedule, chapter-scene-assembly,
chapter-scene-source-plan, native-turn-source-authority. Either give them `FIXED` entries or record why they are bridge-only.

### F4. Class-level receipt checkers that never name a mode of their class (inferred, static)

The general form of the mouth and face-and-hand receipt lead. `lineage.write_receipt` checks a worker receipt with one
matcher per execution class. After `studio/receipt_binding.py` (which now binds seven finishing modes exactly), ten modes
remain whose class matcher never names them, so the matcher's default branch decides:

| execution class | matcher in `studio/lineage.py` | modes the matcher never names |
|---|---|---|
| in-process-visual-finish | `visual_finish_matches` | observed-render |
| in-process-preview-media | `preview_media_matches` | native-preview-depth-map, native-preview-joint-readback, native-preview-label-map, native-preview-rgba |
| in-process-depth-rank | `depth_rank_matches` | depth-rank-ledger, depth-rank-raster |
| in-process-design-return | `design_return_matches` | design-art-raw |
| in-process-sound | `sound_matches` | sound-master, sound-stems |

This is a reading of the source, not a reproduced bypass: a default branch that is the correct specific check for one mode
(likely for observed-render and the sound pair) is fine. Each needs one look to confirm the default branch checks that
mode's own output kind and format. Re-list with `python3 studio/integration_audit.py --json` (`receipt_binding`).

### F5. Optional roles a required role depends on (inferred)

Seven roles are `optional=True`, carry blocking gates that no required role owes, and are listed as a direct predecessor
of a required role. `production_contract.examine` only raises MISSING_ROLE for non-optional roles, so whether their absence
is caught depends on a role-specific shape check in the consumer:

| optional role | blocking gates only it owes | required consumer |
|---|---|---|
| environment-props | environment-art-owner, source-art | prop-render-work |
| grounded-jump-source-authority | source-authority | stage |
| grounded-turn-force-authority | grounded-turn-force-authority | approved-continuity-compile, camera, shots, wind-transition-evidence, world-directive-evidence |
| local-sfx-sources | rights-listening, source, source-listening, source-rights | reviewed-sfx-binding |
| native-amodal-mask | independent-amodal | observed-render |
| native-observed-empty-plate | plate-replay | observed-render |
| native-observed-mask | observer-delivery | observed-render |

Some of these are optional by design (a story with no jump needs no jump authority). The request is a paired contract test
per row: the consumer with the optional role absent in a story that needs it must be refused, and accepted in a story that
does not. No such pair was found for these rows; none was written here because each needs its department's fixtures.

### F6. Sample-story names in production-path files outside the legacy fence (observed)

`studio/legacy_fence.LEGACY` fences 17 historical files. These unfenced files still name the sample stories:

| file:line | what |
|---|---|
| grey3d/render.py:15 | tone table keyed by the sample cast |
| plan/coverage.py:13, 58 | command-line entry loads the sample chapter plan; the file is inside gate code closures |
| film/fix.py:5, 19-22 | one-off patch script for the sample scene |
| grey3d/fix2.py:1, 11; fix3.py:1, 8; fix4.py:1, 5; fix5.py:11 | one-off patch scripts for the sample scene |
| world/world_storm_street.py:4, 17; world/test_world.py:4 | sample world fixture and its check |
| finish/art_worker.py:2 | docstring example only |

`qa/observer.py:12, 164` is reported by the scan but is a generic hairstyle word, not a sample dependency.
None is in the runner, contract, policy, gate routing or department graph. Proposal: add the patch scripts and the sample
world fixture to `LEGACY`; move the tone table in `grey3d/render.py` and the `plan/coverage.py` entry to read their cast and
plan from the project.

### F7. Test files the registry does not name (observed)

100 of 691 files in `regress/` are not values of `registry.SUITES` (`suites.unregistered_test_files` in the audit JSON).
Some are helpers; the rest are suites that no registered rule can cite as evidence. The three suites added by this lane are
among them because `registry.py` is not this lane's file. Proposed entries:

    'studio_integration_audit':'regress/studio_integration_audit.py',
    'studio_integration_source_pairs':'regress/studio_integration_source_pairs.py',
    'studio_integration_stale_retake':'regress/studio_integration_stale_retake.py',

## Nice to have

### F8. A refused release leaves the previous report on disk (observed)

`run.py PROJECT.json --release ID DEST` with a target that is not a final film exits 3 at the release pre-check before any
stage runs and does not rewrite `gate-report.json`. `studio_app.py status` then shows the stage states of the previous run.
Nothing is released and nothing is approved; the hazard is a reader taking old RAN rows as the result of the refused command.
Proposal: write a report whose release section carries the NOT FINAL FILM problem, or remove the old report on refusal.

### F9. Every runner invocation rebuilds the rule registry (observed)

A run of a nine-stage text-only project takes about 20 s in a fresh interpreter and 40 s under a profiler, of which
`registry.Registry.__init__` (code closure walks and rule wiring) is 24 s and receipt code digests 9 s. A second run in the
same interpreter takes 9 s. Correctness is unaffected; it bounds how many end-to-end runner tests are affordable.
Proposal: memoise `code_closure.parsed_imports` by file hash within a process.
