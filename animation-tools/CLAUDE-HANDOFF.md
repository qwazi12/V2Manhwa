# Claude handoff: finishing department and integration QA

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
