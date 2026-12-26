# Gap register and roadmap

## Gap register (highest priority first)
| # | Gap | Root cause | Impact | Proposed solution | Depends on | Where | Accepted when |
|---|---|---|---|---|---|---|---|
| G1 | Gates do not block | assembly never reads verdicts; no record of what was approved | failed drawings reach the film; "BLOCKED" is a printout | production manifest: every artifact has id, version, hash, inputs, verdict; assembly refuses anything without PASS and a matching hash; a changed input marks everything built from it stale | none | new `studio/manifest.py`; called from `comp.py`, `chapter.py`, `sound.py` | REG-14, REG-15, REG-16 are caught; changing one byte of a sheet makes its composite and sequence verdict stale |
| G2 | No orchestrator | stages run by hand | cannot run a chapter without Claude; no retry or resume | one runner that reads the dependency table, runs what is ready, retries failed calls, resumes from the manifest | G1 | new `studio/run.py` | the sample rebuilds from crops to gate report with one command and survives a killed process |
| G3 | No in-between stage | never built | 2–5 drawings a second; 16 of 22 sample shots fail the movement check | pose guides rendered from the bake at the target cadence (the rig already has every frame); in-betweens drawn between two approved keys; exposure sheet stored | G1, G5 | new `film/inbetween.py`, `film/xsheet.py` | shot V reaches 12 drawings a second and passes the sequence gate; exposure sheet lists every drawing and hold |
| G4 | Checks blind beside known faults | each check written for one past mistake | four planted faults missed | frame-count check; cut-to-cut position check; contact holds carried across shots; all checks read the bake, one source | none | `gates/blocking.py`, `gates/interaction_check.py`, `grey3d/check3d.py`, new `gates/timeline.py` | REG-10..13 are caught; movement check and camera gate accept a bake file |
| G5 | Chapter 34 typed into general tools | grew from one test | a new story fails at `comp.py`, `jobs.py`, `sound.py`, `run_all.py` | project file naming scene, shot plan, world, times; tools take it as an argument | none | `film/*.py`, `gates/run_all.py` | the storm-street world runs through bake, checks and a grey composite with no code edits |
| G6 | Scene authoring is manual | no tool turns a shot row into paths, poses and camera | 1.5 days for 30 s; the real bottleneck | shot templates (walk to, run to and brake, turn, catch, fall, draw weapon, speak) that expand a plan row into path and pose keys, then pass the existing checks | G5 | new `grey3d/actions.py` | the six sample movements are regenerated from rows and pass joint, blocking and contact checks |
| G7 | Design is collages | sheets collect crops; nothing draws a model sheet | costume drift between drawings (18 identity failures last night) | per character: turnaround, expression sheet, costume and prop sheet, colour model, each approved once and hashed; drawing step must cite the version | G1 | new `design/model_sheet.py` | identity failures on a re-drawn sequence fall below 5 percent by the judge, and each drawing names its design version |
| G8 | No colour stage | colour comes inside each generated drawing | colour shifts drawing to drawing | colour model per character and per lighting state; numeric check of flat colour areas against it | G7 | new `film/colour_check.py` | a drawing with a wrong robe colour is failed with the measured difference |
| G9 | Backgrounds not tied to world or layout | new plates made from text | damage and light do not carry between sequences | plates painted over the layout render, with damage and light read from the world state at that time | G5 | `film/plates.py` | the same wall shows the same damage in every later plate; checked by comparing fixed regions |
| G10 | Rig is one adult human | scope of the sample | no props, weapons, creatures, cloth | prop attach points and held-object constraint first (the sword), then a simple creature rig | G4 | `grey3d/figure.py`, new `grey3d/props.py` | a sword stays in the hand through a swing and the grip check fails when it is moved |
| G11 | Story completeness unchecked | no tool | three script panels missing from the plan went unnoticed until this audit | coverage report: every story panel is in a shot or has a written reason | none | new `plan/coverage.py` | report lists 004_001, 004_005, 004_006 for the current plan |
| G12 | Effects and sound keyed to one chapter | hardcoded shot letters | not reusable | effects and sound cues driven by world events (blast time, wind, footfalls) from the project file | G5 | `film/comp.py`, `film/sound.py` | storm-street gets rain and footfalls with no code edits |
| G13 | No editable export | never built | owner cannot adjust a shot outside the tool | export layers per shot (plate, character cells, effects) with the exposure sheet | G3 | new `film/export.py` | a shot opens as separate layers in a standard editor |
| G14 | Duplicate and dead code | history | confusion about which gate is current | retire `shot-test-01`, `fix*.py`, numbered shell scripts into an archive folder; one gates folder | G1 | repo | one documented entry point per stage |
| G15 | Provenance and rights | handled by another project | nothing records where a panel came from or that the source is authorised | intake record per chapter: source, date, hash, authorisation flag; final export refuses without it | G1 | new `studio/intake.py` | export of an unflagged chapter is refused |

## Roadmap
Each milestone ends with its tests passing and a short evidence file in `audit/`.

**M0 — Make the gates real (G1, G4, G11).**
Manifest with hashes and verdicts; assembly refuses blocked or stale inputs; frame-count, cut-continuity, carried-contact checks; coverage report.
Done when: REG-10 to REG-16 are all caught, and the sample cannot be assembled while shot N or V_pair2 fails.

**M1 — One command, any project (G2, G5, G14).**
Project file; orchestrator with retry and resume; chapter names removed from general tools; old code archived.
Done when: the sample and the storm-street world both run from one command each to a grey composite and a gate report, with no code edits between them.

**M2 — Movement first, at cadence (G6, G3, G10 sword only).**
Action templates; previs sampled at 24 steps a second; pose guides at the chosen cadence; in-between stage; exposure sheets; held prop.
Done when: the regression scene (chapter 34, "Fall back!" to the catch) is rebuilt through the pipeline at 12 drawings a second baseline, 24 on the catch, and passes every deterministic gate and the sequence gate, reviewed at 24 fps.

**M3 — Design and colour (G7, G8, G9).**
Model sheets with versions; colour check; plates from layout and world state.
Done when: identity and colour failures on the regression scene are under 5 percent and damage persists across plates.

**M4 — Finish and deliver (G12, G13, G15).**
World-driven effects and sound; layered export; intake record.
Done when: the regression scene exports as film, contact sheets and layers, with an intake record, from a clean checkout.

**M5 — Second story.**
Run a different authorised scene through M0–M4 with no code edits.
Done when: it completes, and the list of things Claude still had to type is written down and is shorter than the scene's shot list.

Order matters: M0 first, because every later milestone relies on a stage being able to trust what it is handed.

## Roadmap revision, 2026-12-26 (after owner and Dot review)
1. **M0 is reported in `audit/M0/M0-EVIDENCE.md`.** It adds, beyond the list above: release and draft are separate and a draft can never be released; source permission is recorded in the manifest from the start; checks run on baked data and on the delivered file's decoded frames; fixtures have a clean baseline per fault, and allowed cases (holds, declared cuts, declared releases, out of view) are tested too.
2. **Design contract before detailed animation.** `design/CONTRACT.md` sets the minimum character and prop pack. Rig scale and costume and prop anchors are required before M2; finished art and colour remain M3.
3. **M2 is technical motion acceptance, not final anime acceptance.** Order inside M2: grey blocking reviewed at speed in several views, then pencil keys, then in-betweens drawn between approved keys with the time-sampled rig as guide. Camera and effects cadence stay independent of drawing cadence. First shots: N support, V arrival and contact, W weight and hold.
4. **Final art and layered export are accepted at M4.**
5. **M5 is stricter.** A second, unrelated, authorised story must run with no shot-specific code edits and no hand-built per-shot drawing briefs. Any creative or owner approval given along the way is logged.
6. **Labels.** The 21-second reference is 504 frames at 24 fps. Our build of that passage is 29.5 s, 708 frames. They are named separately everywhere from now on.
7. **Held back until coverage and design are settled:** shot-level cuts and additions to the 96-shot plan, the 24 gap shots (not approved by default), and ancestor and phoenix packs. Violent moments are to be implied through silhouette, impact and reaction.
