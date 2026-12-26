# Anime studio audit — summary, capability matrix, new-story assessment
Date: 2026-12-26. Code: V2Manhwa, branch feature/animation-tools, commit 5ef183f plus this audit. Paths are inside `animation-tools/`.
Test scene: chapter 34, "Fall back!" to the catch (the passage of the 21-second reference cut). Our build of it is 29.5 s, 708 frames at 24 fps.
Evidence: `diagnostic.json` (produced by `diagnose.py`, run twice today, no drawing, no render, no paid call). Anything not executed today is marked "by reading" or "not verified".

## Verdict in five lines
1. What exists is a set of working tools and checkers around one hand-built scene. It is not yet a studio: there is no orchestrator, no job state, no approvals ledger, and no in-between department.
2. The deterministic core is real: world engine, rig, bake, joint, movement, camera, blocking and contact checks all execute in under 30 seconds in total and reproduce byte-for-byte.
3. The gates are advisory. Assembly (`film/comp.py`, `film/chapter.py`) never reads a verdict or a file hash. A failed, changed or missing drawing still reaches the film.
4. Every creative decision between panel analysis and the baked scene (screenplay, shot plan, camera, poses, drawing briefs) was typed by Claude into chapter-specific Python files. A new story would stop there.
5. Four of four faults planted in the baked movement data were missed by the checkers that read it. Nine of nine known past mistakes are still caught.

## Capability matrix
Status words: OPERATIONAL (runs, makes its artifact, passes its gate, hands off), PARTIAL (runs for the sample, gaps listed), PROTOTYPE (ran once, hardcoded or manual), DOCUMENTATION ONLY, MISSING.

| # | Department | Worker (file) | In → out | Auto or manual | Evidence today | Status |
|---|---|---|---|---|---|---|
| 1 | Source intake, panels, provenance | none of ours; reads `MANHWA_PROJECT/crops`, `pages`, `audio` made by the separate recap project | pages → 93 panel crops | external | 93 crops read; no provenance or rights record in our tools; fails with a KeyError if the setting is absent | PARTIAL |
| 2 | Story analysis, screenplay | `analyse_chapter.py` (panel records), `plan/chapter34.py` (shot list, typed by Claude), `check_story.py` | crops → `records/*.json` → shot rows | analysis auto (Codex); screenplay manual | 87 of 93 panels have a record (the 6 without are credits or blank). Plan covers 73 panels; 3 panels the recap script uses are not in the plan (004_001, 004_005, 004_006). No tool reports this | PROTOTYPE |
| 3 | Research | `research_series.py` | title → `research.json` with sources | auto (web) | ran earlier; not re-run today. Covers who-is-who only. Anatomy limits are the owner's chart typed into `joint_check.py`. Nothing for architecture, materials, culture | PARTIAL |
| 4 | Character design | `make_characters.py` | records + crops → one collage sheet per character (22 made) | auto | sheets exist. They are collages of panel crops: no turnaround, no expression sheet, no costume or prop sheet, no colour model | PARTIAL |
| 5 | Asset library | `world/asset_register.py` | records → `assets.json`, cutouts | auto | 128 assets from 25 of 93 panels, verdict PASS (earlier run). No downstream tool reads it | PARTIAL |
| 6 | World, maps, persistent state | `world/engine.py`, `world/qa.py`, `world/test_world.py`, `world/deliver.py` | world file → state of everything at any time, map, timeline | engine auto; world file typed by Claude | self-test ALL PASS (2.4 s), courtyard gate "WORLD HOLDS TOGETHER" (1.1 s), second unrelated world exists. Painted backgrounds are not driven by it: last night's plates lost the sequence 3 damage in sequences 4 to 6 | PARTIAL |
| 7 | Storyboard | `grey3d/storyboard.py`, `film/plan_sheet.py` | scene → three frames per shot; plan → sheets | auto from manual plan | sample has a grey storyboard; other five sequences have text rows only | PARTIAL |
| 8 | Cinematography | `grey3d/shots34.py` (typed), `grey3d/cam.py`, `grey3d/camera_gate.py` | shot plan → eased camera path → verdict | plan manual, gate auto | CAMERA GATE: PASS, one written exception (0.9 s) | PARTIAL |
| 9 | Layout, perspective | `film/sheets.py guide` (Blender), `film/plates.py` | baked poses → pose guides and cell windows | auto, sample only | 37 guides exist; not re-run today. Needs Blender installed | PARTIAL |
| 10 | Rigging | `grey3d/figure.py` | path + pose keys → every joint | auto from manual keys | one adult human figure. No props, weapons, cloth, hair simulation, creatures or effects rigs | PARTIAL |
| 11 | Blocking, previs | `grey3d/scene34.py` (typed), `grey3d/bake.py`, `gates/blocking.py` | scene → `bake.json` (708 frames, 5.7 MB) → five-view preview | bake auto; scene manual | bake 3.9 s, identical bytes twice. Blocking: 16 PASS, 5 NEEDS REVIEW, 1 FAIL (shot N foot slide) | PARTIAL |
| 12 | Biomechanics, physics, contact | `grey3d/joint_check.py`, `grey3d/check3d.py`, `gates/interaction_check.py`, `gates/blocking.py` | bake or scene → verdicts with rule, frames, expected, observed | auto | all execute; joint PASS, movement PASS, contact INT-01..05 PASS on the one declared contact. Planted faults missed: see 02-GATES | PARTIAL |
| 13 | Key animation, timing | `film/jobs.py` (briefs typed by Claude), `film/sheets.py draw`, `film/chapter.py draw` | guide + references + brief → six drawings per sheet | drawing auto (Codex image tool); briefs manual | 37 sample sheets; 81 rough sheets last night in 41 minutes. No exposure sheet: timing lives in code | PROTOTYPE |
| 14 | Supervision, fidelity | `film/sheet_gate.py`, `film/repair.py`, `film/chapter.py judge`, `gate/image_gate.py` | sheet → verdict, repair loop | auto (AI judge) | last night's 81 sheets: 31 PASS, 50 FAIL (contact or weight 30, jump or repeat 28, identity 18, background 12). Repair loop kept a failing sheet for the catch after three rounds | PARTIAL |
| 15 | In-betweens | none | | | | MISSING |
| 16 | Background art | `film/plates.py`, `film/chapter.py plates` | layout or text → painted plate | auto | sample plates painted over grey layout; last night's 10 plates made from text, not layout | PARTIAL |
| 17 | Colour, materials, light | none as a stage | | | colour arrives inside each generated drawing; no palette, no colour model, no check | MISSING |
| 18 | Effects | inside `film/comp.py` (storm, dust, haze, blast), drawn effect sheets | | procedural + drawn | works for the sample; every effect is keyed to chapter 34 shot letters | PROTOTYPE |
| 19 | Compositing | `film/comp.py` | plates + cells + bake → 708 frames | auto | measured earlier: 708 frames in 51 s. Shot letters and layer rules hardcoded. Not run today | PROTOTYPE |
| 20 | Editing, dialogue, sound | `film/sound.py` | bake + recap audio → `sound.wav` | auto, sample only | footfalls and blast timed from the rig. No dialogue, no music, no editor, no cut list | PROTOTYPE |
| 21 | QA, regression | `gates/run_all.py`, `regress/run.py`, `film/sequence_gate.py`, `film/shot_gate.py` | everything → one report | auto | report runs in 8.1 s and says BLOCKED; regression 9 of 9 caught. Nothing stops assembly when it says BLOCKED | PARTIAL |
| 22 | Final video, contact sheets, export | `film/story_sheet.py`, `grey3d/film.py`, ffmpeg | frames → mp4, story sheets | auto | mp4 and sheets exist. No layered or editable project export | PARTIAL |
| 23 | Production management, approvals | none (five one-off shell scripts) | | | no manifest, queue, retry policy, artifact versions or approval record | MISSING |

Counts: OPERATIONAL 0, PARTIAL 14, PROTOTYPE 5, MISSING 4.
No department is marked OPERATIONAL because none hands a gated, versioned artifact to the next stage without a person in between.

## If a completely different story arrived tomorrow
**Would run unchanged** (given panel crops in a folder):
- Panel analysis, labelled sheets, character collage sheets, asset register (`run_chapter.py`). Needs a cast description file written first.
- World engine and its gate, once someone writes the world file. A second world already proves this.
- Rig, bake, joint check, blocking, contact and regression checks, once someone writes the scene and shot files. They take the plan module from a setting; some defaults still say `shots34`.
- Camera gate (takes module names as arguments).

**Would fail or not exist:**
- `film/comp.py`, `film/jobs.py`, `film/sound.py`, `film/story_sheet.py`, `gates/run_all.py`, `film/sheets.py`: import `shots34` / `scene34` by name and contain chapter 34 shot letters, times (10.2 to 39.7 s) and effects.
- `film/chapter.py`: character looks, world directions and all 74 shot rows are chapter 34 text.
- Any non-human character, any prop or weapon in a hand, any vehicle, cloth or hair physics.
- In-betweens, colour models, dialogue, music, orchestration, approvals.

**Would still need Claude by hand:** the cast file, the screenplay and shot list, the world file, every path, pose key and camera for every shot, every drawing brief, deciding which failed drawings to keep, and running each stage in order. For the 29.5 second sample that was about a day and a half of work.
