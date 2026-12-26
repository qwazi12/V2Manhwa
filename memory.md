# MEMORY — V2Manhwa

## Current State
- This repo is the single home for the manhwa animation tools (owner decision, 2026-12-25). Code and plans only: no panels, pictures, video or audio are stored here.
- Tools live in `animation-tools/` on branch `feature/animation-tools`.
- Local folders are given by environment settings: `MANHWA_PROJECT` (the chapter's project folder with `crops/`, `pages/`, `audio/`) and `PIXEL_STUDIO` (only for the old shot test). Tools stop with an error if one is missing.
- Chapter 34 sample (about 30 seconds, 22 shots): review cut 2 rendered. Sequence gate: 6 shots pass, 16 fail (too few drawings per movement).

## Pending / Next
- Full chapter 34 animation: plan every shot from the whole chapter, block in grey, pass the gates, then draw.
- In-between drawings so every movement has a drawing each 1/12 second.
- Missing checkers: prop and grip, effects (numeric), likeness between frames.
- Rights check before any finished video is published.

## Log (append-only, newest first)
### 2026-12-26 01:09 ET — Work now lands on main
- Owner asked that commits go to main. main was fast-forwarded from 561307c to 1d3b707 (all six animation-tools commits, no merge commit, no force). Whole tree scanned first: no private details, no media, no key or env files.
- From now on commit directly on main. feature/animation-tools is left in place at the same commit and is no longer used.

### 2026-12-26 00:58 ET — Studio audit (no implementation)
- Owner asked for a full capability and architecture audit before any more production. Done, read-only for the pipeline; only an audit folder and a diagnostic script were added.
- Where: animation-tools/audit/2026-12-26/ (summary and capability matrix, architecture, gates and diagnostic, gaps and roadmap, inventory, diagnostic.json).
- Verified by running today: world self-test, world gate, bake (reproducible), joint, movement, camera, blocking, contact, regression (9 of 9), all-gates report. Not run: drawing, plates, Blender guides, compositing, sound, AI judges.
- Findings: 23 departments = 0 operational, 14 partial, 5 prototype, 4 missing (in-betweens, colour, production management, plus no orchestrator). Gates are advisory: assembly reads no verdict. Four of four faults planted in the baked movement were missed. Plan omits three panels the recap script uses (004_001, 004_005, 004_006).
- Last night's 10 plates and 81 sheets: kept as rough reference only. Independent judge finished: 31 pass, 50 fail.
- Next (not started, waits for owner): milestone M0, make the gates real.

### 2026-12-25 — Whole-chapter plan
- Owner asked for the full chapter animation. Read all 93 panels in order: one location (the palace courtyard at night), six sequences.
- Added `animation-tools/plan/chapter34.py` (96 shots, 2 min 39 s: 72 staged from panels, 24 new gap drawings) and `film/plan_sheet.py` (planning sheet builder).
- State: sequence 2 is the sample (review cut 2; 6 of 22 shots pass the movement check). Sequences 1 and 3 to 6 are planned on paper only: not yet blocked in grey, not drawn.
- Shot lengths and the new gap shots are our own choices, provisional until the owner approves.

### 2026-12-25 — One repo
- Moved the full tool set here from the private working copy: film tools, grey 3D tools, all gates, regression library, world engine, chapter 34 plans.
- Replaced local folder paths with environment settings. Scanned the commit for names, paths and keys: clean.
- Verified: files copied and scanned. Not re-run here: the gates (they run in the working folder, results in the log above).
