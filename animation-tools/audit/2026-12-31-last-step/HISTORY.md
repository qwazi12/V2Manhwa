# How the videos were made

Times are US Eastern, 2026-12-31, from the session log and file times. From first order to delivery: about 21 minutes.

## Stage by stage

| Stage | What happened | Made by | Output, handed to |
|---|---|---|---|
| Script | the owner's four-line story, used as typed | owner | text |
| Beats, storyboard | no document; went straight into code | Claude, by hand | `FEET`, `FALL`, `SHOTS` tables |
| World | bridge and sky drawn; broken edge placed at x = 0 | Codex images, Claude layout | deck-run, deck-edge, sky |
| Character design | reused DRAFT chapter 34 sheets, not approved | Dot's sheets | references for the orders |
| Assets | 13 orders, 14:13:17 to 14:17:22; `bridge` and `grip` not used | Codex image tool | `art/*/drawn.png`, then `art.py`, 17 parts |
| Rig | two-bone arms and legs in `move.py`; picture joints typed in `dress.py` | Claude, by hand | skeleton and cut-out fit |
| Blocking, key poses | foot marks and body keys typed with times (14:14:52) | Claude, by hand | `movement.json` |
| Breakdowns, in-betweens | curves between keys, 240 samples a second; none drawn | code | 2,401 samples |
| Biomechanics | bone lengths fixed; no balance, force or stopping-distance check | code | none |
| Camera | 9 shots typed in `stage3d.py` | Claude, by hand | `camera.json` |
| Effects | leaves, dust, streaks, hair and cloth curves | code with typed numbers | scene files |
| Colour | whatever came in the drawings, plus tinting of far limbs | Codex, code | scene files |
| Compositing | Bloodshot draws P, then H, then P's second hand | Bloodshot | `raw-24/48/60.mp4` |
| Editing | cuts are inside the shot table | Claude, by hand | none |
| Sound | made by code, no recordings | `sound.py` | `sound.wav` |
| QC | 11 checks written for this sample | `check.py` | `checks.json`, all PASS |
| Export | FFmpeg, H.264, 1080p | FFmpeg | three MP4s |

Rounds: 14:19:39 Blender stage; 14:22:49 first dressing; 14:23 to 14:27 about ten fix-and-render attempts; 14:28:34 full run; 14:30:33 two more fixes and a full remake; 14:32 delivered.

Command: `make.py`, which runs `art.py`, `move.py`, `sound.py`, `stage3d.py` (in Blender), then for each rate `dress.py`, Bloodshot `hybrid_scene.blood`, FFmpeg, and finally `check.py`. **Risk:** `make.py` deletes the old finals before it starts, so it must never be pointed at the frozen folder.

## Tools

| Tool | Version | Licence | Used for | Alternative we already had |
|---|---|---|---|---|
| Bloodshot | commit `6429ad0` | MIT | drawing every frame | layers and assemble (`finish/`) |
| Blood compiler | 0.0.23 (`f3fc22c`) | MIT | builds the Bloodshot scene | none |
| Blender | 5.3.1 | GPL (general knowledge, licence file not checked) | grey preview, camera | same tool, through `grey3d/` |
| Codex CLI image tool | CLI 0.180.0-alpha.5.1, read today | service | 13 drawings; model name not recorded | same, through `gate/draw.py` |
| FFmpeg | 8.1.2 | GPL build | encode, sound | same |
| Python, NumPy, OpenCV, Pillow | 3.13.2, 2.3.5, 5.0.0, 12.2.0 | open source (not checked one by one) | all scripts | same |

Computer: Apple M4, 16 GB, macOS 15.6.1. Why the separate route was chosen: speed. No comparison with the existing studio was written down at the time.

**Reusable:** Bloodshot scene player `hybrid_scene.blood`, the sampling method (one 240 Hz movement for every rate), parts of `sound.py`. **Scene-only:** `move.py`, `stage3d.py`, `dress.py`, `art.py`, `draw.py`.

## Time and cost

| Step | Seconds |
|---|---|
| 13 drawings | 26 to 57 each, 577 added up; several ran at once |
| art, movement, sound, Blender | 2.5, 0.5, 0.4, 5.1 |
| dressing, 24 / 48 / 60 | 3.1 / 3.4 / 3.5 |
| Bloodshot, 24 / 48 / 60 | 9.5 / 13.1 / 14.1 |
| finishing, 24 / 48 / 60 | 4.3 / 6.3 / 7.3 |

No paid API or credit was used. Codex and Claude ran on existing subscriptions; their share of plan usage was not measured.

## Frames

The movement has 240 samples a second. Frame n shows sample 10n at 24 fps, 5n at 48 and 4n at 60. No frame is interpolated and no two neighbouring frames are the same picture. What is held on purpose is the drawing: 16 exposures of a new face or key drawing in all three versions. Everything between is the same cut-outs moved and bent, not new drawings.

| Shot | Time (s) | First frame 24 / 48 / 60 | Camera centre x, y; view width (m); roll, start to end |
|---|---|---|---|
| A run | 0 to 2.0 | 0 / 0 / 0 | 7.62, 1.02; 5.3; 0 to 2.27, 0.98; 4.7; 0 |
| B slip | 2.0 to 2.62 | 48 / 96 / 120 | 0.62, 0.36; 2.1; 4 to 0.30, 0.40; 2.3; 6 |
| C stop | 2.62 to 3.08 | 63 / 126 / 158 | 2.62, 0.82; 3.4; -3 to 2.50, 0.80; 3.3; -4 |
| N face | 3.08 to 3.5 | 74 / 148 / 185 | one picture |
| T teeter | 3.5 to 4.0 | 84 / 168 / 210 | 0.62, 0.98; 4.3; -3 to 0.50, 0.95; 4.1; -4 |
| D catch | 4.0 to 5.6 | 96 / 192 / 240 | 0.50, 0.95; 4.1; -4 to 0.22, 0.82; 3.5; -2 |
| E hands | 5.6 to 7.0 | 135 / 269 / 336 | pictures only, not tied to the skeleton |
| F haul | 7.0 to 8.6 | 168 / 336 / 420 | 0.20, 0.80; 3.9; 5 to 0.95, 0.95; 3.6; 1 |
| G relief | 8.6 to 10 | 207 / 413 / 516 | 1.08, 1.27; 2.6; 0 to 1.05, 1.32; 2.3; 0 |

## What is in the picture

| Kind | Items | Source picture |
|---|---|---|
| Actor H, rescuer | torso, skirt, 2 thighs, 2 shins, 2 shoes, 2 upper arms, open and gripping forearms, 4 faces | `hero-parts`, `hero-faces`; `hero-front` in shot N |
| Actor P, falls | same parts, plus ponytail | `pony-parts`, `pony-faces` |
| Hands, shot E | both arms, then both grips | `grip-open` + `free-arm` to 5.90 s, then `grip-two` |
| Scenery | bridge run, broken end, sky, mist, glow | `deck-run`, `deck-edge`, `sky`; mist and glow by code |
| Effects | leaves (52 behind, 9 in front), water, dust, wind streaks, contact shadows | drawn by code |

Far arms and legs are darkened copies of the near ones. Asset versions are the hashes in [file-manifest.json](file-manifest.json); the assets had no version numbers.

Events: gust from about 0.8 s; slip 2.05; rescuer brakes 2.76; falling character turns 2.80; lunge from 4.0; catch 4.62; second hand 5.92; pull from about 7.2; second hand lets go 8.30; release 8.85; pat 9.3. Contact points: rescuer's right palm and falling character's right palm share one point; falling character's left palm goes to a point 40% of the way from the rescuer's hand to his wrist. Layer order from the back: scenery, back leaves, P, H, P's second hand, front leaves. It never changes.

## Typed in by hand for this scene

| File | What |
|---|---|
| `move.py` 9 | body sizes |
| `move.py` 40 | `FEET`: every footstep, time and position |
| `move.py` 51 | `FALL`: lean angles over time; also catch, grab and release times |
| `stage3d.py` 10 | `SHOTS`: every cut, camera position, width and roll |
| `dress.py` 9-12 | picture joints, face boxes, face schedule |
| `art.py` 11-13 | cut-out boxes in each drawing |
| `draw.py` | 13 order texts and DRAFT references |

Stale-input risk: `make.py` reuses whatever drawings are in the folder and does not check that they match the orders.

Contacts: catch 4.62 s, second hand 5.92, second hand lets go 8.30, release 8.85. The per-frame tables (sample, shot, art, joints, camera, grips, layer order) and labelled sheets for all 1,320 frames are kept privately, not in this public repo.
