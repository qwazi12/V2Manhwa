# Actual policy/route inventory

**Current status (2027-01-01 05:35 ET):** This file's original table below is the historical Dec 31 baseline, not today's route count or completion status. The [current build board](BUILD-BOARD.md) and [frozen exact gate inventory](verification/2027-01-01-0525-b8a0cc7b/README.md) supersede it. The latest independently measured policy inventory has 635 policy pairs and 775 distinct mapped rule/checker identities, including 102 signer-required roles, 123 missing/insufficient test metadata, 358 deferred current evidence and 52 absent/excluded/conditional routes; no module mapping or unused callback errors. There is no production PASS claim.

The ordinary native profile's code routes and selected worker declarations are distinguished from the separate legacy supplied-art background actual-raster route, which remains explicitly unbuilt/held despite new metadata adoption work. Genuine source, owner/reviewer, physical, optical, audio and artistic evidence is still required. Use the read-only `studio/active_gate_audit.py --json` against a frozen source tree for exact per-route inventory; exit 1 means unresolved coverage, not a script crash.

Snapshot from the current development code at a84f4fd, 18:01 ET Dec 31. This is a code-level inventory, not a claim of production acceptance. The owner has explicitly deferred all new sample/video/media creation until the studio is fully built.

Executed the real imports of studio/policy.py and studio/gateset.py and counted every policy (kind, gate, version) tuple. There are 86 total: 55 executable routed machine gate pairs, 7 explicit human signer gate pairs, and 24 unwired/unbuilt pairs. A route existing by itself is not evidence of correctness or eligibility. Several newer worker modules are already built and awaiting their exact route registration.

| Policy kind | Missing or unwired gate | Next actual code lane |
|---|---|---|
| plan | coverage cov-2 | legacy registered chapter plan adapter; preserve panel coverage and explicit exclusions |
| plan | frames tl-5 | legacy exact native conversion/rounding adapter |
| actor-state-tracks | actor-art not-built | numerical state gate exists; scoped stage review plus independent final observer evidence |
| actor-state-plan | plan not-built | exact world compiler replay against registered story/layout/state directives |
| actor-visibility | visibility not-built | independent camera/guide visibility geometry; actual pixel verification downstream |
| air-tracks | physical-air not-built | exact native air replay plus separate material/force evidence |
| air-spec | spec not-built | world compiler replay against independent effect/material roster |
| air-roster | roster not-built | independently derived cast/props/material scope, not producer self-labels |
| wind-field | physical-wind not-built | exact authored span/field/units and source/material scope; no unmeasured force certification |
| asset-pack | visual-art not-built | independent design/pixel observer contract and owner scope; no automatic trust of reference art |
| cel-job-set | dispatch not-built | gated actual artist/provider dispatch implementation with exact job/receipt; no invocation now |
| cel-return-set | visual-art not-built | independent observation checked against returned actual pixels, when available |
| cel-candidate | visual-art not-built | exact independent part/side/actor/camera/pose and paint proof |
| background-layout | layout not-built | registered world/geometry compiler and exact projection scope |
| background-plate-catalog | catalog not-built | exact signed plate and source/material lineage |
| background-requests | visual not-built | actual independent background art, coverage/depth/lighting proof downstream |
| bloodshot-render-candidate | render-proof not-built | guarded renderer and current exact output receipt; actual host smoke deferred |
| sound-worker-report | listening not-built | typed sound master with current cues/stems/narration and independently scoped listening review |
| sheet | sheet-1 | legacy explicit checked/converted character sheet; never label legacy draft approved |
| cel | cel not-built | native returned candidate/current identity/approval adapter; preserve legacy evidence separately |
| plate | plate not-built | native current approved plate/catalog and independent visibility/lighting adapter |
| sound | sound not-built | native current sound master; do not approve untyped audio |
| film | sequence not-wired | final independent temporal/semantic observer with exact decoded frame/source scope |
| film | shot not-wired | independent shot-level source/intent/performance judgment, not renderer's own labels |

Explicit human gates: metric-layout review, renderrequest render owner, final-mux-intent master-mux owner, bloodshotlayers bloodshot-art owner, design owner, preview review, film playback owner. These are not development defects. No user key or artwork approval has been fabricated.
 
Implementation criterion: all production-relevant pairs must have a real routed executable technical/semantic checker or a properly bound human review for judgments that cannot be automated. Legacy artifacts must retain explicit checked compatibility/migration or fail closed with a clear reason; never silently classify as approved. Missing evidence must remain unwaivable. Actual media-specific acceptance tests will stay pending under the owner's build-first direction until every department has executable code and routes. Then ask scope for the first controlled test and independently revalidate. 
