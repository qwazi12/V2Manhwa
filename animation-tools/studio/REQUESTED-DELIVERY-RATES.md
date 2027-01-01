# Requested delivery-rate contract migration (open)

The user may request one or more of 24, 48, 60 fps. The normal plan’s
24 fps authoring lattice is separate from delivery choice: it can define
authored cuts/drawing cadence without requiring a delivered 24 fps movie.
The 240 Hz native clock and 48 kHz common PCM are independent of both.

Current code intentionally remains on its verified shared 24/48/60 closure.
The exact common-mix checker supports any explicit nonempty ordered permitted
subset, but downstream production must not claim subset support until the
whole exact source and frame contract has migrated.

## Confirmed current boundaries (923e3ffd)

* `studio/production_contract.py:rates_of` accepts supported subsets, sorts
  them and formerly defaults an absent project rate to 24; its optical and
  ordinary-prop profiles explicitly require all three. The graph's requested
  per-output roster must remain exact, not silently widened.
* `plan/planner.py:delivery_grid` requires 24 in the requested delivery list
  and computes the common grid against 24 authoring fps. The sealed plan
  stores authoring `fps` and a descriptive timing reason, but no typed
  delivery roster. `studio/plan_compilation.py` and
  `studio/source_normalization.py`, `studio/chapter_project_entry.py`,
  `plan/{chapter_scene_native,chapter_scene_record,chapter_native_record}.py`,
  `series/chapter_coverage_record.py`, and `studio/project_factory.py`
  contain explicit all-three authoring calls.
* `motion/stage.py:clock` and shot validation require every supported rate,
  and `motion/worker.py:pack` reports all three exports. A 24-only horizon
  of 10 ticks at 240 Hz is valid at 24 but not at 60; a 60-only four-tick
  output is valid natively but cannot be a whole 24 fps authoring frame.
* `finish/shot_plan.py:derive,aligned_slots` checks all three; `finish/xsheet.py`
  uses 24 as drawing cadence, _build takes rates but check requires all three.
  `finish/layerplan.py`, source visual guide and raster/backend/observer paths
  inherit rate-dependent exposures. `render/request.py` derives its rate
  map from the exact exposure sheet.
* `finish/soundplan.py:_build` hardcodes XS.RATES; sound editorial/local
  matching, `finish/sound_master.py:report_scope,assemble`,
  `finish/local_sfx_mix.py`, `finish/local_sfx_package.py`,
  `film/mux_worker.py:expected_rows,master_binding,observation_base`,
  `film/local_sound_mux.py`, and `film/optical_master.py:sound_scope`
  currently require the complete shared all-rate set. Final decoder derives
  per-film rate from exact intent; current obligations also project shared
  rate evidence. Do not remove required-rate evidence from any gate.

## Coordinated migration requirements

1. Source/episode planner: add typed exact `delivery_rates` to the sealed
   plan and independently bind to project declaration/current reviewer.
   Distinguish internal 24 fps authoring cadence from actual output roster.
   For natural timing, choose source-compatible shared cut grid for only
   requested rates plus the truly needed internal authoring lattice. If a
   60-only duration cannot be exactly represented in current 24fps authoring
   data, hold or offer explicit revised authoring representation, never
   silently round narration or fabricate a frame. Persist exact native time
   and rational ownership across scene assembly/narration retime.
2. Physics/native: propagate that sealed complete roster through stage,
   motion and shot proof; validate exact requested horizons and cuts, and
   independently retain necessary authoring/drawing cadence constraints.
3. Exposure/render/observer: derive selected exact roster from authoritative
   typed parents; reject extra/missing/duplicate or stale rate evidence,
   preserving all requested frame counts, timestamps and source role IDs.
   Do not infer output fps from a filename or one visible frame.
4. Sound: use same sealed rate roster in sound plan, worker, independent
   common 48k PCM proof, local mix/master and listening scope. Per-rate
   delivery still proves same exact source PCM and complete source scope,
   not individually re-synthesized sound. No relaxed cue/source/listening.
5. Film/release/obligations: exact profile/role map and independent decoded
   output proof at each requested rate, one shared mix, no extra destination
   or automatic owner/reviewer approval. Version affected rules and reject
   old records for changed scope. Keep all current three-rate controls.

Owner coordination required because this crosses planner, native physics,
renderer, obligation projection, production contract and finishing modules.
No production readiness or actual media execution is inferred from a
subset helper test.

## Required data-only controls before media

Two unrelated source episodes at 24-only and 48/60-only, plus reversed
declared order, all-three historical compatibility, duration legal for
24-only but incompatible with 60, off-grid requested cut, missing/extra/
duplicate rate, stale sealed rate plan, mismatched local/procedural master
roster, altered exact common PCM, and final output without current independent
source/rate approval. No provider, renderer, codec or actual audio needed
for structural tests.
