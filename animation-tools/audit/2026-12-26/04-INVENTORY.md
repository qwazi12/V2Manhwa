# Inventory of tools and source files

Code version: V2Manhwa branch feature/animation-tools, commit 5ef183f plus this audit. Paths are inside animation-tools/. Lines counted on 2026-12-26.

| File | Lines | Stated purpose (from the file's own header) |
|---|---|---|
| SCHEMA.py | 11 | Structured record for one manhwa panel. All boxes are x0,y0,x1,y1 as 0-100 percent of the FULL panel. |
| analyse_chapter.py | 47 | Usage: analyse_chapter.py CROPS_DIR CAST.md OUT_DIR [panel ids...]   One record per panel; finished panels are skipped, so it can be re-run. |
| build_board_ch34.py | 62 | (no header) |
| check_story.py | 29 | check_story.py BOARD.json LOG_DIR [--facts FILE] [--only "new 03,new 05"] [--jobs 4] Runs EVERY frame of a story sheet through the anatomy gate, original panels included  |
| film/chapter.py | 223 | Whole-chapter drawing route. One fixed courtyard, one background plate per sequence and direction, six drawings per shot staged from its manhwa panel. chapter.py plates / |
| film/clean_k.py | 5 | (no header) |
| film/comp.py | 214 | comp.py [every Nth] : puts the drawings into the world. Layers, back to front: painted plate (re-projected for camera moves), storm, cast shadows, characters, flying ston |
| film/fifth.sh | 5 | (shell script, one-off batch) |
| film/fix.py | 23 | (no header) |
| film/fix6.py | 13 | (no header) |
| film/fix7.py | 13 | (no header) |
| film/fix8.py | 25 | (no header) |
| film/fix9.py | 11 | (no header) |
| film/fourth.sh | 10 | (shell script, one-off batch) |
| film/jobs.py | 50 | What to draw for chapter 34. Looks come from the full chapter pages. |
| film/plan_sheet.py | 31 | Chapter planning sheet: every shot of the plan in order. Manhwa panel (yellow) or NEW gap drawing (green), start time, length, what we see, MOVES, and where the shot stan |
| film/plates.py | 56 | plates.py [NAME...]: painted backgrounds over the grey layout, and hand-drawn effect sheets. Plate camera is saved so moves can be re-projected. |
| film/refs.py | 7 | Clean reference crops from the original pages (lettering avoided where possible). |
| film/repair.py | 25 | repair.py [NAME...]: check -> repair only what is listed -> check again, two rounds at most. A new version is kept only when the gate finds less wrong with it. Every vers |
| film/second.sh | 3 | (shell script, one-off batch) |
| film/sequence_gate.py | 58 | SEQUENCE GATE (temporal continuity and action-reaction). sequence_gate.py [IDS] Judges the frames IN ORDER, never one by one. For each shot: every second frame of the fin |
| film/sheet_gate.py | 19 | ANATOMY AND CONTINUITY GATE for a whole drawing sheet. sheet_gate.py NAME... -> gate/NAME.json. Fail closed: no answer is a fail. Judges each of the six drawings alone an |
| film/sheets.py | 73 | sheets.py guide NAME... / draw NAME... : one sheet = six moments of one movement, drawn as the real characters over the checked poses, then cut into cells. Every cell rem |
| film/shot_gate.py | 21 | FINISHED-SHOT GATE. shot_gate.py [IDS]: six frames of the finished shot, the last frame before it and the original panel are inspected together. Fail closed. -> gate/shot |
| film/sound.py | 34 | Sound made from the same rig as the picture: footfalls come from the feet, the blast from the world's blast time. Narration is the recap's own voice, only the lines that  |
| film/story_sheet.py | 36 | Story sheet from the finished film: for every shot the manhwa panel it comes from (yellow) or NEW (green), three film frames in order, timing, what moves, and each gate's |
| film/third.py | 30 | third.py: redraws asked for by the finished-shot gate. Old sheets stay in versions-3/. R gets a wider window first, because its hair ran into the edge of the cell. |
| frame_grid.py | 41 | Usage: frame_grid.py BOARD.json OUT_PREFIX [columns] Draws a frame grid. BOARD.json: {"title","root","frames":[{"id","shot","kind":"manhwa"/"new"/"grey"/"final","image"," |
| gate/common.py | 19 | (no header) |
| gate/draw.py | 52 | THE ONLY WAY TO REQUEST A CHARACTER IMAGE.  draw.py JOB.json JOB: {"frame","brief","refs":[max 4 images],"sheet","before","after","out","log","previous_plan"}   ("sheet", |
| gate/image_gate.py | 85 | GATE 2, after drawing. image_gate.py IMAGE FRAME_ID LOG_DIR [--box x0,y0,x1,y1] [--sheet MODEL_SHEET] [--before IMG] [--after IMG] [--plan PLAN.json] AI eyes describe, co |
| gate/lock.py | 8 | need_pass(image, frame, log): every later step calls this. Raises unless this exact file passed the image gate. |
| gate/plan_gate.py | 67 | GATE 1, before drawing. plan_gate.py PLAN.json [PREVIOUS_PLAN.json]    exit 0 = may be drawn, exit 1 = blocked. Pure arithmetic and bookkeeping, no AI. Angles in degrees. |
| gate/recheck.sh | 5 | (shell script, one-off batch) |
| gate/test_plan_gate.py | 17 | (no header) |
| gate/trial.sh | 5 | (shell script, one-off batch) |
| gates/blocking.py | 93 | SPATIAL BLOCKING GATE. blocking.py SHOT_ID [bake.json] -> ch34/blocking/ID.{mp4,png,json} One world state per timestamp, shown from five views at once (top, side, front,  |
| gates/interaction_check.py | 32 | INTERACTION CHECKER. Every contact is a timed event: approach -> touch -> grip -> load transfer -> support. events(bake, shots) reads `meet=[(who,hand),(other,joint)]` (a |
| gates/run_all.py | 27 | ALL GATES, one report. python3 gates/run_all.py  -> ch34/gates-report.json, exit 1 while anything FAILS (the film may not be called finished). Each of the fourteen gates  |
| grey3d/bake.py | 23 | Positions of everything for every frame, for Blender. Loose stones come from the world engine's physics. |
| grey3d/cam.py | 12 | Camera path from a shot plan: eased, never constant speed. path(shot,t,root) -> eye, look, fov, roll |
| grey3d/camera_gate.py | 98 | CAMERA GATE. camera_gate.py PLAN_MODULE SCENE_MODULE OUT_DIR [danger x,y,z] Measures the real camera path against the shot plan. A written reason (ok='...') in the plan t |
| grey3d/check3d.py | 47 | Gate for the grey movement: reach, ground, planted feet, sudden jumps, necks, contacts, people standing inside each other, and who is really in frame. |
| grey3d/figure.py | 105 | Jointed grey figures. Every joint of every person at any moment, from a path (where they are) and pose keys (what the body does). World: x screen right, y up, z away. Yaw |
| grey3d/film.py | 10 | film.py FRAMES OUT.mp4 SHEET.jpg : caption bar with the story sheet's frame name, encode, contact sheet, and a check that no frame is a frozen copy. |
| grey3d/fix2.py | 18 | (no header) |
| grey3d/fix3.py | 15 | (no header) |
| grey3d/fix4.py | 8 | (no header) |
| grey3d/fix5.py | 11 | (no header) |
| grey3d/joint_check.py | 33 | joint_check.py [bake.json]: measures every joint of every moving figure in every frame against the normal range of motion (the owner's reference chart). over the chart =  |
| grey3d/look.py | 6 | (no header) |
| grey3d/render.py | 66 | Blender: draws the baked frames in grey. blender -b --factory-startup -P render.py -- OUT [first last step] |
| grey3d/run_table.py | 12 | Tabulates the owner-approved eight-pose run (pixel-studio pillar-09-run/cycle.py, used unmodified) for the film's figures. python3 run_table.py PATH_TO_pillar-09-run -> r |
| grey3d/scene34.py | 48 | Chapter 34 sample v2, corrected against the full chapter pages (see QC-ch34.md). Distances are our own; order, facing and action are the chapter's. Danger is always scree |
| grey3d/scene34_v1.py | 94 | Chapter 34 sample, 10.2 s to 39.7 s of the story sheet. Distances are our own choice; order, action and timing are the sheet's. |
| grey3d/shots34.py | 27 | Shot plan for the chapter 34 sample. Written before drawing; camera_gate.py judges it. World: x right, y up, z away. Danger is at +x. move: what the camera does. cam=(eye |
| grey3d/storyboard.py | 14 | storyboard.py: start, middle and end frame of every shot with its caption, from the grey scene. |
| make_characters.py | 32 | Usage: make_characters.py CROPS_DIR CAST.json OUT_DIR   Collects every appearance of every character from the records into one reference sheet each, by level. Matching us |
| make_sheets.py | 22 | Usage: make_sheets.py CROPS_DIR OUT_DIR   Draws every record onto its panel and writes one searchable page (index.html), a full CSV list and a report of gaps. |
| plan/chapter34.py | 95 | Chapter 34, whole chapter: every shot in order. One row per shot:  id / panel or NEW / seconds / what we see / MOVES A panel id means the shot is staged from that manhwa  |
| regress/run.py | 48 | REGRESSION LIBRARY. Every mistake we have already made, kept as a test: the checker named must still catch it. python3 regress/run.py [bake.json]   -> exit 1 if any known |
| research_series.py | 19 | Usage: research_series.py "SERIES TITLE" CHAPTER "short scene description" OUT_DIR Looks up who is who on the public web and writes research.json. Facts only, own words,  |
| run_chapter.py | 7 | One command for a chapter:  run_chapter.py CROPS_DIR CAST_NAME OUT_DIR ["SERIES TITLE" CHAPTER "scene"] Needs CAST_NAME.md (how to recognise people) and CAST_NAME.json (t |
| shot-test-01/assemble.py | 37 | Put the approved drawings together. Refuses any frame that did not pass the gate. |
| shot-test-01/assemble2.py | 39 | Test shot 1 inside the world: wind, light, shadow, dust and leftovers all come from ch34-courtyard.json. Layers saved separately. Locked: every drawing must have passed i |
| shot-test-01/draw_sheets.py | 16 | draw_sheets.py A/B : one sheet of six drawings over the rig's poses, flat green behind, then split into frames. |
| shot-test-01/gate_one.sh | 2 | (shell script, one-off batch) |
| shot-test-01/grey.py | 57 | Shot test 1: Younghoon's strength gives out. Grey movement in our own rig, no Blender. Private test. grey.py -> grey.mp4, keys.png, guide-A.png, guide-B.png, rig-check.js |
| shot-test-01/hairfix.py | 14 | (no header) |
| shot-test-01/measure.py | 14 | Compare each drawing with its rig pose: size, place, and whether the planted front foot stays put. |
| shot-test-01/redraw.py | 23 | (no header) |
| shot-test-01/retouch.py | 12 | Colour-only repair: darken the pale left forearm wrap to match the right one; drop loose scraps. No shapes change. |
| world/asset_register.py | 53 | ASSET REGISTER (world gate, sections 1 and 2). asset_register.py RECORDS_DIR CROPS_DIR WORLD.json OUT_DIR FIRST LAST [rules.json] Takes every element the panel analyser r |
| world/deliver.py | 130 | deliver.py WORLD.json OUT : refuses a world that fails its gate. Makes map, scale chart, timeline, cause-and-effect diagram, grey blocking film, every-shot contact sheet  |
| world/engine.py | 143 | World engine. One world file in, the true state of everything at any moment out, whether or not a camera sees it. Metres, seconds, kilograms. x = screen right of the main |
| world/from_panels.py | 19 | from_panels.py CROPS RECORDS OUT : collects what the panel analyser saw of the world, with its panel, as evidence for a world file, and builds the environment model sheet |
| world/qa.py | 105 | World gate, fails closed. qa.py WORLD.json   exit 0 = the world holds together. Every fault names time, thing, defect and fix. |
| world/test_world.py | 20 | Plants one fault at a time in a good world. Every one must be caught, by the right check. Also proves the physics. |
| world/world_ch34.py | 48 | Chapter 34, palace courtyard, from 'Fall back!' to the catch. Sizes and distances are our own choice unless a panel is named. |
| world/world_storm_street.py | 17 | A second, unrelated world: a modern street in a storm. Proves the engine is not built around one chapter. |
