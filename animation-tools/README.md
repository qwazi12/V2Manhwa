# Animation tools

## Start here
- One command runs any project to a grey film and a gate report: `python3 studio/run.py projects/NAME.json`. See `RUNBOOK.md` (run, resume, logs, failures, release, signatures) and `CONFIG.md` (project file, release policy, roles).
- Nothing here is approved for release. The sample is blocked by failed movement and blocking gates, nobody is enrolled as owner, and the film, plate and sound checks are not all built.

Turns comic panels, or an original story, into planned and checked animation. Code only: no panels, drawings or chapter data are stored here. Use artwork you have the rights to.

Needs Python 3 with OpenCV and NumPy, ffmpeg, and the Codex command line signed in (for reading and drawing pictures). The plan gate and the world engine need no AI.

| Step | Command |
|---|---|
| Research a series | `research_series.py "TITLE" CHAPTER "scene" OUT` |
| Record every detail of every panel | `analyse_chapter.py CROPS CAST.md OUT` |
| Labelled panels, characters in 3 levels | `make_sheets.py CROPS OUT`, `make_characters.py CROPS CAST.json OUT` |
| Collect what the panels show of the world | `world/from_panels.py CROPS RECORDS OUT` |
| Build and check the world | `world/qa.py WORLD.json`, `world/deliver.py WORLD.json OUT` |
| Story sheet | `frame_grid.py BOARD.json OUT_PREFIX 6` |
| Anatomy check of the whole story sheet | `check_story.py BOARD.json LOG --facts CAST.md` |
| Draw a character frame | `gate/draw.py JOB.json` |

## Anatomy and movement gate
Before drawing, `plan_gate.py` checks the planned body by arithmetic. After drawing, `image_gate.py` traces limbs and enlarges and counts every hand and foot. FAIL means redraw, REVIEW means a person looks, only PASS is approved. `lock.py` refuses a frame that did not pass or changed afterwards.

## World engine
A world is one JSON file: places, things, forces, lights, events and shots, each with its source. The engine runs everything on one timeline, on camera or off. One set of forces moves hair, cloth, rain, dust and loose objects. Every change is logged with its cause and stays until something changes it. Laws that differ from ours must be written down with a source.

`qa.py` blocks a world with wrong scale, collisions, impossible speed, floating objects, movement or events without a cause, people ignoring something loud beside them, hair or cloth against the wind, light from the wrong side, a camera crossing the line, gaps in time, or a thing drawn differently from its recorded state.

`deliver.py` makes the map, scale chart, state timeline, cause and effect diagram, grey blocking film, contact sheet and continuity report. It refuses a world that fails.

Example: `world/world_storm_street.py`, an invented street in a storm.

## Tests
    python3 gate/test_plan_gate.py     # 16 planted faults
    python3 world/test_world.py        # 21 planted faults, plus falling, wind, rain and memory

## Limits
- An AI does the looking in `image_gate.py`. It can miss faults and can disagree with itself. A person has the last word.
- Physics is simplified: boxes, bounces, drag and wind. No soft bodies, water simulation or breaking objects.
- `gate/draw.py` and `run_chapter.py` have not been run on a real job.

## Contact, blocking and regression checks

- `gates/interaction_check.py`: each planned contact as a timed event (approach, touch, grip, weight transfer, support). Rules INT-01 to INT-05.
- `gates/blocking.py`: spatial blocking on the grey rig. Braking distance against d = v²/(2a), instant stops, bodies sharing space, jumps, foot slide, balance. With a shot id it writes a five-view preview with grid, paths, facing arrows, contact markers and a speed graph. The plan module is named by the `PLAN` environment variable.
- `regress/run.py`: past mistakes rebuilt as tests. The checker must still catch each one.

Every record is `{rule, verdict, shot, frames, expected, observed}` with verdict PASS, FAIL or NEEDS REVIEW.
