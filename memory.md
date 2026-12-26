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
### 2026-12-25 — One repo
- Moved the full tool set here from the private working copy: film tools, grey 3D tools, all gates, regression library, world engine, chapter 34 plans.
- Replaced local folder paths with environment settings. Scanned the commit for names, paths and keys: clean.
- Verified: files copied and scanned. Not re-run here: the gates (they run in the working folder, results in the log above).
