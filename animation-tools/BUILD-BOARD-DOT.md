# Studio build board: Dot takeover
Updated 2026-12-31 17:49 ET. Predecessor: BUILD-BOARD.md at Claude's 17:27 handoff. This addendum supersedes its status column, not FOUNDATION.md or the owner's acceptance criteria. Source checkout and old sample unchanged. All branches/commits below are local development work; **not an approved production release**.

Legend: **Built** = implemented + targeted tests; **Routed draft** = exercised through the actual studio on synthetic fixtures, no approved art; **Open** = integrated verification, semantics or implementation incomplete. Counts refer to pinned synthetic regression suites, not independent end-to-end episode acceptance.

| Lane | Current implementation / evidence | Remaining acceptance |
|---|---|---|
| A1 series canon | Existing intake/registry/shotseed; new source-bound chapter reader bridge being implemented | Full chapter and as-of prior series records, exact panel/asset/script provenance, no future spoilers |
| A2 typed story | Existing planner a83cb93; known unsupported free-text cases deliberately blocked | Live two readers, adjudicated ambiguity, chapter and unrelated story exact coverage |
| A3 independent reading | 7fee7bb launcher 10 mock tests; Dot registered blind trial 1 fingerprint before seeing Claude's | Claude's distinct registered fingerprint; compare both sealed readings; signed reviewer, no silent semantic loss |
| A4 narration | Astra 28/28; exact waveform timing and word/shot alignment; voice gate | actual narrated chapter with verified audio/words/film time and all cues |
| B1 coordinates/clock | Native motion3 conversion, exact clock, prior independent projection and extreme-number checks | actual routed lineage, no legacy mix |
| B2 motion | b132bee 8/8, a458de5 shipped runner 7/7; two unrelated plan fixtures/native clock | generic metric layout from constraints; supported action semantics, actual complete hard shot |
| B3 action library | Generic solver supported native walking, waiting/look etc.; unsupported verbs refuse | run/slip/brace/grip/catch/release/prop and complex force controls, exact phase semantics |
| B4 persistent world | actor/prop state + canonical native wind; root c63e48d/0283158 8/8 actual manifest; Astra air 25/25 | actual source actor-state/effect plan workers, independent stage and final visual validation |
| B5 camera | Actual solver camera output/matrices, independent MCAM 13/13 under review | exact checker route, lens/axis/framing and stage-level review across multiple subjects |
| B6 grey preview | Native motion/camera data now emitted by registered worker | actual generic preview worker consuming those same current records; not original hardcoded Last Step |
| C1 skeleton | Character rig gates; cumulative FK and actor identity corrected (F3) | current full combined tests; approved real models and articulation |
| C2 sheets | F2 168 baseline, corrected real observation mapping, 38/38 C2 current signature controls | independent full combined F2, actual approved source-faithful sheets |
| C3 packs | Astra current signer a9680e1: 48/48; on-record 12/12 C3, actual signed synthetic catalog accepted but pack remains review | routed real pack visual and owner approval from actual source, no draft used as approved |
| C4 drawings | Older gated worker retained; exact new art job/returned cel manifest in progress | runner-derived drawing jobs, receipt for actual model, source/actor/side/pose/camera validation, independent finished pixels |
| D1 coverage | F1 200/200 previous and combined registry repair 200/201; final fixture closure proof corrected, rerun pending | complete current registry/receipts and real end-to-end coverage incl every unit |
| D2 physics | d84afbe 426/426 before final narrow TL06/SHA change +15/15 new adversarial, M0 97 public | full current merged suite, exact support/collision and meaningful real choreography |
| D3 image/audio | F4/F7 151/151 on old base, combined repair32/32; actual typed raster+ledger11/11 | final independent pixel observer and decoded frame/audio checks against approved inputs |
| D4 observer | obs-2 trusted process evidence, actual canonical per-part mapping, review-only diagnostic wrapper | real semantic observer independent of renderer, actual visual controls, registered/enrolled by owner; registry intentionally empty |
| D5 lineage | Integrated receipt publication, immutable nested files, actual witness, current source input, 10+1 live boundaries | unsigned whole-folder forgery known limit, maintain exact live revalidation; verify final pipeline |
| D6 repair | Original three bypasses closed; actual runner coverage/voice refuses partial fixture and repair cannot say READY if runner blocked | actual department workers repair a real defective hard shot and revalidate exact units, final release only when clear |
| E1 exposure | a27dab2 full per-rate coverage/typed holds, shipped F8 technical positive | actual approved cels and cadence visual readback |
| E2 layers | Current sampled geometry, prop/occlusion/layer ordering, per-frame ledger | actual real art and independently observed layer associations |
| E3 world background | E3 sampled planner35/35, manifest gate9/9, canonical signed plate controls | geometry generated from canon, art only once approved, full-resolution coverage and lighting |
| E4 sound | sound plan causal cues, native wind; 4ce3cb1+80a9698 12/12 original non-musical WAV worker, narration only supplied | typed approved stems then separate final mux exact clock/audio check, no invented cue or unsupported cloth |
| E5 Bloodshot | 8f91267 real installed hybrid_scene parser 3 synthetic frames + typed raster4dd5067, 21 checks | actual generic GPU/CPU renderer/mux with approved raster, no self-reported landmark approval |
| E6 export | exact encoded PTS gate with author/actual native prefix checks; old assembly not final | one new approved draft film + audio and full decoded frame check, same scene across 24/48/60 |
| F1 runner | e3f5e54 typed native/F8/C3/BS routes actual 6 tests, next world/camera/sound route integration | complete combined M1, all relevant exact live rule evidence, no not-built gate bypass |
| F2 full project | old F_all handcrafted fixture is still diagnostic/incomplete; actual worker & finishing routes individually verified | one generic source-to-motion-to-render hard beat, unrelated story (without code changes), chapter test and no fake release |
| F3 cache | assets/reuse current typed fingerprint; combined25/25 | approved reusable real assets, invalidation and cache metrics under actual runner |
| F4 cost/latency | studio/accounting 19 unit controls; no spend, same worker measured wall/compute in actual test receipts | actual sample/chapter acceptance time, storage and model costs with approved budget |
| K physics kernels | earlier 106/106 independent plus above F3 actual tests | calibrated real geometry/force/visual evidence; no universal claimed correctness |

## Architecture (actual planned integration, not a claim of completion)
```mermaid
flowchart TD
  SRC["Typed story / authorized chapter + canon + narration"] --> READ["Two sealed readers / comparison"]
  READ --> PLAN["Story plan, beats, coverage, narrator clock"]
  PLAN --> GEO["Metric scene constraints → layout"]
  PLAN --> STATE["Persistent world/actor/prop/effect obligations"]
  GEO --> MOT["Native movement + camera stage / exact clock"]
  STATE --> MOT
  ASSET["Approved design sheet → rig → reusable actor/prop pack"] --> MOT
  MOT --> MG["Independent motion, support, timing, camera, world gates"]
  MG -->|pass / scoped review| PREV["Grey inspection"]
  PREV --> JOB["Approved source-bound drawing jobs"]
  ASSET --> JOB
  JOB --> CEL["Observed cel + exact exposure + layer ledger"]
  MG --> CEL
  STATE --> BG["World-bound backgrounds / wind / particles"]
  MG --> SFX["Causal sound plan + original SFX + supplied narrator"]
  CEL --> RQ["Approved render request"]
  BG --> RQ
  RQ --> BS["Bloodshot backend (generic)"]
  BS --> QC["Independent final decoded pixels + continuity"]
  SFX --> MIX["Exact audio/video mux"]
  QC --> MIX
  MIX --> LAST["Timeline, sound, source, coverage, owner playback"]
  LAST -->|all clear + lawful source/owner signature| RELEASE["Release candidate"]
  MG -->|failure| REPAIR["Responsible worker repair + revalidate exact units"]
  QC -->|failure| REPAIR
  REPAIR --> MG
```
Every transfer must use current registered parent hashes. Independently measured technical checks are distinct from source/design/story judgments. A stage-level scoped reviewer may judge complete geometry; missing evidence is unwaivable; final pixels cannot be validated before they exist.

## Still open, highest priority
1. Finish connecting all actual typed gate routes and actual art job/renderer/mux workers. Do not equate mock reader or parser lint with actual art/render proof.
2. Finish current combined independent F1/F2/F8/M1/F_all runs, route all relevant rules and produce executable receipts. Unknown/unwired/missing rules block.
3. Freeze two independent story readings and resolve actual disagreements before plan is promoted; complete heldout test.
4. Owner-approved source/design/render scope; only then one hard shot through the real studio from the plan, not another standalone Last Step. Independently review anatomy, motion, every relevant character, environment and finished pixels.
5. Full 10-second Last Step 24/48/60 and unrelated story with no per-story code rewrites. Measure full authorized chapter/narrated recap throughput, not estimate an untested 24–32 hour target.

No provider calls or credit spend, no released material, no public main changes. Claude capped at 17:27; Dot owns takeover integration until an explicit RESUME and non-overlapping handoff.

### 17:50 ET evidence update
- Generic metric layout 6b8e451: 7/7 tests, two unrelated plans solve from authored **regions**, geometry and rig dimensions rather than exact hand-entered actor positions; actual shipped runner diagnostic layout→motion→camera bundle. This does not prove arbitrary inferred layout or advanced choreography.
- Independent camera 236e926: 14/14 tests, live exact parent binding and separate stage-level review. No final pixels certified.
- Chapter reader bridge bdb1c408: 10/10 mock local chapter intake controls, exact enriched sealed panel/series context; launcher binding of enriched bytes still in progress.
- Actor-state Astra ae74cac 24/24; nine previously passing malformed lifecycle/metadata controls now fail. Recompile old actor tracks, preserve physical-force review.
- **New independent blocker:** Astra reran motion under stricter F3 (aad4f9e) and found both generic story fixtures fail SUP-04: heel/ball contact claims omitted; standalone solver also allowed missing presence and duplicate camera shot IDs. Assigned motion worker exact patch-level measured contact windows, full lifecycle and unique shot guards. Do not treat earlier 8/8 or 7/7 as acceptance of the current stricter code.
- Bloodshot synthetic 3-still backend smoke: actual lint passes, actual still execution returned "failed to open scene reader"; no output published. Renderer worker investigating concrete CLI/path cause on synthetic input only. No claim of real rendered footage.

### 17:55 ET owner decision and verified code checkpoint
The owner directed at 17:51 ET that the **entire studio must be built before test videos or samples**. Therefore render/codec/media-producing tests are paused, including small synthetic still or movie smoke tests; retain test code and run only code, data, parser/lint and integration dry-runs. Existing authorized fixture media may be read for checking, not recreated. Build every worker first. The owner also instructed at 17:54 ET to always save to GitHub so both builders read the same information. This branch is the shared code-only GitHub development source; main is preserved until integrated acceptance and later controlled video verification.

New verified engineering results:
- C3/E3/world/sound/ledger/motion worker/F3/F2 independent combined 4625fed: 332/332 total across ten targeted suites. These are component/integration fixtures, not an end-to-end acceptance.
- Actor-state, world gate, typed reader, chapter bridge and independent camera at 2ced152: 24+8+10+10+14 data tests passed before the legacy M0/M1 media-producing tasks were stopped for new owner direction.
- F1 actual combined after fixture digest repair: 202/202. Chapter reader execution: mock 5/5 and bridge 10/10, typed launcher 10/10, planner165/165, no live provider.
- Motion support/lifecycle/duplicate-shot fix 2a0f817: 8/8 motion,2/2 boundary,15/15 F3. Root actual strict safe rig staging 66ce40d: 6/6, raw producer path ignored, changed current bytes rejected.
- Native terminal contact release-null fix 96d04a5: pure6/6; actual exposure37 drawings and exact rates, no invented release/footstep/terminal sound.
- Registered generic pipeline at 1984339: actual source→plan→layout→stage→motion→camera→shots→exposure→layerplan→sound, all data outputs generated. TEMP, export, XS, LP PASS; support, camera, rig and SP held for real review; layout independent replay namespace defect under fix. 52 layers / 396 native export frame rows.
- Native cel candidate and actual Bloodshot worker integrated as code, final decoder 09a6adc 9/9 pure data tests, no actual final MOV approval.
- Further active lanes: independent world-plan generator, native grey guide description, general DAG scheduler, difficult generic contact action library, exact mux plan and final route wiring, independent Astra QA. Claude's usage resets 18:10 ET; communicate exact branch claims before resuming.

### 18:00 ET checkpoint
- DAG resource-controlled scheduler 0b0ca455 14/14 pure fake-worker controls, dependency/timeout/resume/immutable snapshot and fail-closed publication; actual production runner hook still pending. Simulated 2s vs 3s for three stages is not episode performance.
- Native guides 646cfdc 8/8 data-only, Blender-compatible numeric description; no renderer invocation. World compiler d3ae595 10/10 from two unrelated numeric story/rig fixtures, exact actor/prop/reaction and air roster/material obligations, unknowns blocked.
- Hard motion cd11d16 3/3 targeted data controls incl two unrelated safe walk/brake/brace/reach paths; unsafe catch refuses actual strict GRP findings. Genuine run/flight, collision-free catch/load-transfer/recovery still outstanding, not a valid hard-shot proof.
- Integration 3206f4f actual generic source-data strict regression 1/1 (85.8s): plan PASS, independent generated metric layout PASS, native temporal/export PASS, exposure PASS, layer-plan PASS; camera/support/rig/stage review, unapproved fixture rig FAIL, sound plan REVIEW missing canonical wind field. Release BLOCKED. No new visual/video/media output.
- Qualified code closure now pins actual submodule and exact registered relative rig bytes; no bypass of path safety. Final decoder + master mux intent routes built; actual codec/render tests deliberately deferred. Runtime native shot/guide/world routes and advanced actions under construction.

### 18:08 ET development checkpoint
- Root independently re-ran 82/82 current data-only tests on b3f2682 (metric layout7, camera14, world10, guides8, DAG14, chapter reader execution5, terminal6, final decoder9, safe rig6, hard actions3); no generated media. Prior full component 332/332 is a different pinned build.
- Production manager 2118df9: durable queue, exact claims/quotas/recovery/readiness 14/14 actual temporary Manifest data tests. DAG real runner adapter in progress.
- Full typed story/chapter independent reader adapter includes installed CLI help/version verification, mock8/8; live invocation hard disabled without trustworthy subscription-only budget evidence and owner scope. No API keys/credits/model calls.
- Native shot compiler actual registered 3/3 and actual generic route dry-run now includes real shot-plan CLI: plan/layout/temporal/export/shot-plan/exposure/layers PASS; review and unapproved rig/source remain blocked. Background contracts, exact native wind, world tracks, legacy 10/10 migration controls, native guide closure and preview command implemented. Actual current policy count is recorded separately in BUILD-OPEN-GATES.md and changes as scopes are added; not a completion percentage.
- Blender preview command code d296b5f 9/9 pure data, native guide CLI e8bf112 /593b5a version3 closure 9/9, no Blender invocation. Actual preview execution deferred.
- Lossless master mux worker 7795f9e 9/9 mocked, sound master7eb3774 11/11 mocked PCM/data, exact source/narrator/approved stems and independent listening; no audio/video generation. Current actual decoder route remains technically bound with owner playback.
- Independent semantic shot/sequence scope a759da6 6/6 pure data tests; every actor, prop, action, beat, shot/cut/world/camera/source unit explicitly derived from original current plan, review only after exact technical decode witness. No renderer self-certification or live model. Actual route/observer interoperability pending.
- Current remaining major build tasks: true run+collision-free catch/load transfer, source/material proof and semantic observer, actual gated painter dispatch, renderer proof/visual-only clip and final semantic checks, native speaker/sound role binding, real DAG runner integration, final audited shared branch. User prohibits sample/codec/render/media tests until full build is complete. 

### 18:10 ET checkpoint (code-only)
- Shared GitHub commit 2a287d3 contains the combined foundation and new integrations; main remains unchanged. The subsequent actual world route checkpoint c8a03b3 is now merged. Claude's usage-reset handoff is posted; live resumption has not been confirmed.
- Genuine run/brake solver 597890a: two unrelated numeric routes, seven measured airborne intervals, gravity, strict contact and support checks; native 24, 48, and 60 views. Advanced catch, load transfer and release remain unproven; no hard-shot acceptance.
- Split world compiler 209b390: 11/11 data tests, separate actor-plan, air-roster and air-spec publication; exact direct registered roster required. Actual shipped source-to-world-to-layer pipeline c8a03b3: 1/1 data-only in 61.1 seconds. All five world checks actually ran, measured technical PASS plus explicit scoped source/material REVIEW; SP still REVIEW for missing authored canonical wind source, and production remains BLOCKED.
- Provider guard bd8da946: 12/12 data-only tests on explicit signed budget/scope, quota, billing and no-overage. Live providers remain disabled pending exact trusted authorization, and no invocation occurred.
- DAG runner adapter f2b9555: 12/12 fake-worker tests with actual temporary Manifest, immutable inputs, lineage receipts and serial gate witnesses. Scheduler **not yet invoked by the real runner**; serial remains default. Actual two independent JSON processes with dependent join, fault, timeout and child-reap before lease reuse must pass through the real integration, with manifest/gate outcome comparison. No speed claim from simulated overlap.
- Final decoder 6b9b635: 9/9 data-only mocked tests, exact ninth sound-master parent. Actual runner-shaped listening/master verdict binding correction is in progress. No encoding, actual codec or audio generation.
- Open active claims: complex motion/catch, source materials and native guide sibling receipt, canonical wind source / gate integration, sound master evidence, OS-isolated data-only DAG process backend, production preflight. No independent semantic observer, real gated artist dispatch, full renderer proof, or actual runner parallel hook accepted yet. These are required build departments, not optional cosmetics.
- No samples, stills, videos, rendering, new sound generation, encoding/mux, paid model use, or production release until the complete studio is implemented and wired and the owner confirms media-test scope. Data-only test fixtures remain diagnostics, not accepted animated scenes.

### 18:14 ET code checkpoint
- Independently reran provider/world/DAG-adapter/final decoder/hard action data suites: **47/47** on the previous merged pin; actual source/world pipeline 1/1 on that pin in 64.1 seconds, no media. New sound/master/mux and semantic scope combined 34/34 pure/mocked tests on 84ea9ea.
- Actual registered sound master gate 96fed6d: runner-shaped live evidence, explicit exact PCM listening/source scope, current signatures and stale/forged review refusal. No media was created; fixture metadata, throwaway signers and mocks only. Semantic review 0f76044 requires exact complete measured FIN01/02/03 native frame and FIN04 PCM block scope, not a partial PASS. 8/8 tests include actual mocked decoder row shapes across all rates.
- Canonical wind source 68dc416: two actual Manifest tests; actual full story/world/wind/exposure/layers/sound-plan dry run 1/1 in 76.5 seconds (worker verified, combined independent replay pending). Explicit authored calm yields SP PASS across all five rule findings; no guessed calm. Every world stage still requires independent source/material/visual review and production remains blocked. No samples, video, credits or release.

### 18:16 ET coordination and source integration
Claude confirmed reset/resumption in the private coordination channel. Six Claude claims are separated: semantic observation, guarded art dispatch/receipt, render proof and intermediate contract, series catalog, optional runner DAG hook, source-only independent CI. Dot retains integration and shared code checkpoints, motion/contact, visibility, source/guide routes, isolated process backend, and reusable project factory. The shared branch remains the single source; main unchanged.
- World source proof e8d84b0 and actual route 1c650e3: exact signed immutable source field/actor/material provenance, source-context negative controls, 11/11 pure source tests and 1/1 actual gate route disposable-key control. Derived physical/visual truth remains reviewed separately. No actual owner approval.
- Native guide v4 b09757f: current registered stage/motion/camera receipt siblings, output SHA, native clock, same exact direct parents and input roster. 10/10 agent data tests; actual full-chain CLI route currently being revalidated.
- Production preflight 03f01b6: 8/8 data tests and targeted 2/2 after tightening; route inventory and exact project stage/record/lease evidence, explicitly distinguishes historical from live machine verdicts, cannot certify readiness. Use current code inventory, not test totals. Current actual count 86 machine routes, 8 human signers, 16 holds including 4 explicit legacy migration holds, out of 110 policy pairs (not a completion percentage).
- Real isolated subprocess backend currently blocked by nested OS sandbox on this Mac; fail closed, no unisolated or privileged fallback. Optional parallel runner integration and proofs in progress, serial execution remains default.
- Root independently reran canonical wind 2/2, source proof 11/11 and full story/world/wind/layer/sound dry run 1/1 in 79.7s at b872e95. Source proof v2 a740f94 adds actual wind-source signed reference/transition and exact SI unit control (13/13 worker tests).
- Data-only process backend 8ad78b5: 8/8 tests, mocked subprocess/group lifecycle with actual Manifest equivalence, fault isolation and no timeout lease reuse. The actual sandbox probe refuses; no real parallel execution proved, serial default. Native actor visibility 4834b13: 4/4 tests, registered camera/motion replay and conservative occlusion; actual generic fixture's unknown geometry remains held until resolved, not falsely declared visible.

### 18:23 ET source-reading and hard-action progress
- Both independent blind-reader fingerprints were registered before exchange. Exact source and request match. The real two-reader comparison at the frozen code returned BLOCKED/NEEDS REVIEW: 52 disagreements (32 conflicting, 20 missing), 7 ungrounded items, 72 unresolved records, five tentative shots. The discrepancy register and source remain private; no holdout disclosure. Claude is independently comparing and the team is investigating generic source semantics, not forcing agreement. This is a working block, not a reliable planner acceptance.
- Native loaded catch 02533a8: actual 12-second integrated run, brake, brace, reach, grip, slip/support, pull/recovery and release, plus independent six-second loaded control. 3/3 worker regression tests, zero strict native F3 FAIL; real material grip and load transfer, exact native rates. Explicit sliding/material/angular-momentum REVIEW remains, no rendered/cinematic acceptance.
- Generic project factory 42a94bb: 6/6, two unrelated complete graphs accepted by actual RUN.load; one actual data-only plan/rig/constraints/layout/stage/motion run produced 721 native samples with no scene-specific helper. Exact authored source/geometry/rig/world/wind/narration contracts still required. Missing input and future art/render remain explicit holds. This demonstrates reusable numeric pipeline construction, not autonomous final story generation.
- Air physical invariant adapter 021aa2b and current actor-state visibility route 690c6eb: measured tether/root/radial/sample and grain support checks, visibility v2 preserves conservative partial/unknown foot and terminal scopes. Actual guide full chain caught path-canonicalization integration defect; repair in progress, no media.
- Art visual QC scopes: asset pack 759a996 146 distinct source/digit/attachment scope controls (6/6); individual cel and complete return set a90f03b 6/6 including actual data-only Manifest/mocked pixel reads; missing art/visual evidence blocks, precise scoped review only. Native background independent observation 6983a55 11/11; actual private preview-proof ff4a148 8/8 mocked supervisor/registered frame integrity. Visual proof routes/approval lifecycle integration pending; no real artwork, renderer or owner review. Diagnostic CelR03 stays blocked pending actual dispatch/receipt.
- Preflight test repair: old fixture referred to source-proof as missing after it was actually connected; replaced negative with explicit still-unwired legacy sheet migration. Independent frozen current run 8/8 PASS. No previously failing real gate was waived.

### 18:27 ET workload and independent verification
The owner has directed that Claude usage be conserved. Dot/Codex now lead bulk implementation/testing. Claude is to checkpoint/release noncritical claims, retain at most two deeply specialized lanes and independent targeted reviews; the shared GitHub branch and five-minute lightweight communication remain. Current worktree handoffs are awaited before taking overlapping files.
- Independent frozen 93f355f run: **62/62 data-only tests** across loaded hard-action, reusable project factory, air invariants, source proof, visibility, cel/pack/background visual scopes and private preview proof. The six-second/12-second loaded motion and reusable factory were actually rerun, not just author reports. No rendered approval.
- Grounding guard 56bfb0c: 9/9 independent paired controls for explicit character reference, invented action, actor kind/spatial attachment, source-linked state polarity and causal connective; standalone, actual reader integration in progress. Independent audit of the frozen trial found candidate-set differences conflated with chosen reference and real missing causal/state/world events, plus five planted false source claims accepted by old grounding. Preserve all true discrepancies, not a numeric agreement target.
- Current CEL visual review v2 5efbbb1 uses quantitative actual alpha checker a594d05 (7/7 pure arrays, plus 6/6 candidate mocked-read/Manifest tests): hard empty/absent/detached; stretch/extent/offset/seam proxy review unless independently calibrated. Native prop continuity affda5d (11/11 worker tests) covers exact identity, wrist-local transforms, grip ownership, fixed geometry, rest and sampled collisions, independent free/inertial/swept collision and material review pending.
- Process preflight da24e03 (3/3 mock tests): strict native macOS and Linux sandbox probes refused; Linux namespaces alone are not exact file isolation. No fallback, no actual parallel process proof, serial default.
- Grounding integration c5f38a7: independently reran **204/204** source-only tests (165 historical planner +14 new grounding +25 chapter/reader). Typed candidate-set-only evidence no longer masquerades as selected-reference conflict; classification conflict remains blocking, exact event-linked state lexical inflections only. Frozen trial rerun on this code (no tuning, no additional provider call): BLOCKED, 31 disagreement rows and 17 separate candidate differences, 26 flagged ungrounded, same 72 unresolved records, three tentative shots. More restrictive grounding exposed additional unsupported statements; not a pass and not yet holdout acceptance.

### 18:36 ET integration checkpoint
- Independent release-boundary review found two material authorization defects; exact source permission and final-film-only delivery boundaries now repaired (dfa0368, 6ba60e4). Root reran 8+11 security controls at frozen 0975881 using disposable signers and nonplayable metadata fixtures; both pass. Historical signed fixtures migrated separately; no real release or owner signature fabricated.
- Claude's released semantic observer 45643c6: independent 37/37 flat-colour numeric pixel fixture cases; distinct-region only, no actual anatomy/identity recognition or enrolled production model. New proof/adapter contract held pending independent current execution witness. Released render proof 13a06e2: 28/28 inert data controls after two first-run fixes; independent actual renderer proof still being built. No rendered media.
- CELV v3 0975881 + native join helper 95051f0: actual registered scope, shared canonical joint/side and native alpha bridge; 7/7 wrapper and 6/6 standalone array controls independently rerun. Known gross ankle/wrist/neck detachment fails; occluded/ambiguous or unmeasured scope remains held.
- Canonical source-state obligations f96ccfe worker 13/13; explicit source event/actor/prop/state/causal scope, unsupported aperture/precipitation/force transitions remain held. Series catalog a88d8c1: 24/24 actual data and disposable signed permission tests; exact as-of source/bytes, future/material/source chronology, full inventory and coverage.
- Generic optional DAG hook 2d6e696: 7/7 actual diagnostic fixture tests, 12/12 adapter tests; current selected direct parent API explicitly diagnostic-only until guard-only dependency refs are immutable in version/fingerprint/lineage. Actual strict sandbox unavailable: no unsafe fallback, production serial default. Canonical production contract da3fdb9: 11/11 checks for missing stages/department/artifact/rate/lineage, not production readiness.
- Updated motion a54b20df: native run at two distinct morphology ratios, previous loaded catch rerun, vertical-arrest force/impulse diagnostic with independent validator; unsupported 3D vertical arrest/multiple grips fail closed. No sample rendering.
- First generic guard data run now includes guide proof: actual 197.4 seconds diagnostic, 288 guide samples and 792 numerical preview conversions; SP/XS/LP/plan/layout/clock/shot passed, production blocked. Second clerk source demonstrated valid pipeline through camera/exposure/layer/guides but a static-object gaze linking discrepancy blocks its world compiler; fix in progress. An incomplete initial source with no place also appropriately blocked.

### 18:44 ET integration checkpoint
- Claude has released all workstreams, with art dispatch/receipt contract imported. Dot/Codex retains build, test and merge ownership; Claude now conserves usage for sparse independent review only. Actual provider executor is not enrolled, no call or charge incurred.
- Production art authorization boundary 5962270: 4/4 data-only guards; exact current project, job-set, owner scope, approved input witnesses, source permission and signed provider guard required before a reservation can be considered. Code-only or unconfigured executor cannot launch. Actual private durable dispatch ledger and distinct non-diagnostic work order/return approval types remain in progress; diagnostic cels are not relabelled.
- Independent observer trust boundary 6fea60c: 4/4 numeric metadata tests; accepts no test-list or caller boolean, exact current production-enrolled receipt only. There is no enrolled real semantic observer; flat-colour regional diagnostics cannot certify anatomy. Explanatory visual workflow delivered separately, not a sample.
- Guard-parent dependency manifest 483fc01 and actual runner/lineage/DAG a3d6346: 6/6 manifest controls and 10 current diagnostic runner cases, 12/12 adapter, 11/11 release boundary. Omitted dependency siblings are version/fingerprint/receipt/cache bound, guard-only cannot satisfy selected data role; mutate/revert invalidates. Supporting closures and release proofs still being independently combined, selected production stays disabled until verified; actual OS sandbox blocked, serial default.
- Native idle 158119c: 5/5 new +8/8 prior motion tests, two numerical morphologies, chest micro-motion passes 4mm calm constraint, stable foot contact and strict native gates preserved; unsupported freeze/unconsciousness held. Current actual second unrelated full native data-run integration under recheck.
- Native raster provenance c329fbf: 16/16 data/mock controls, independently verifies exact current derived part/plate source, actor/side/pose/time and matching approved source pixels. Legacy diagnostic raster/actual draft art, matte/shadow/set/effects and unsupported plate projection remain blocked. Independent RPO 642083c 21/21 plus legacy proof31/31: exact known opaque compositing, wrong native visible layers/frame reuse fail, translucent calibration remains review; renderer execution/visual acceptance not proved.
- Guard-aware sound/final ba8ee58: 36/36 data/mocked tests, recursive guarded input freshness, exact nine selected mux roles, signed scope; actual media encode/decode tests deferred. Source security fixture migration d014f48 94 targeted metadata controls, no full media-capable suites. No sample, credit use, new owner release or main change.
